"""One image and a constrained Yes/No answer, using HF's official ONNX exports."""
from pathlib import Path
import time
import numpy as np
from PIL import Image
import onnx
from onnx import numpy_helper as nh
import onnxruntime as ort
from tokenizers import Tokenizer
ROOT=Path(__file__).resolve().parent
QUESTIONS={'ring_insert':'Is the colorful ring around the central wooden peg? Answer Yes or No.',
           'eye_drops_to_basket':'Are the eye drops inside the basket? Answer Yes or No.'}
PROMPTS={'neutral':'Check whether the robot completed the task.',
         'skeptic':'Look for evidence that the robot failed.'}

def compatible(path):
    # ORT CPU lacks this unsigned-activation × signed-weight ConvInteger kernel.
    # Shift both weight and zero point by 128, preserving w - z exactly.
    g=onnx.load(path)
    node,=[n for n in g.graph.node if n.op_type=='ConvInteger']
    w,z=[next(x for x in g.graph.initializer if x.name==node.input[i]) for i in (1,3)]
    assert 'patch_embedding' in node.name
    before=nh.to_array(w).astype('int16')-nh.to_array(z).astype('int16')
    for a in (w,z):
        assert [n.name for n in g.graph.node if a.name in n.input]==[node.name]
        arr=nh.to_array(a)
        assert arr.dtype==np.int8
        a.CopyFrom(nh.from_array(np.asarray(arr.astype('int16')+128,dtype='uint8'),a.name))
    np.testing.assert_array_equal(before,nh.to_array(w).astype('int16')-nh.to_array(z).astype('int16'))
    onnx.checker.check_model(g)
    return g.SerializeToString()

class Reader:
    def __init__(self,size):
        d=ROOT/'cache'/str(size)
        self.tok=Tokenizer.from_file(str(d/'tokenizer.json'))
        self.tok.no_padding()
        self.tok.no_truncation()
        self.answers=[self.tok.encode(s).ids for s in (' Yes',' No')]
        assert self.answers==[[9230],[2838]]
        opts=ort.SessionOptions()
        opts.intra_op_num_threads=2
        opts.inter_op_num_threads=1
        opts.add_session_config_entry('session.intra_op.allow_spinning','0')
        def session(name):
            p=d/'onnx'/(name+'_int8.onnx')
            return ort.InferenceSession(compatible(p) if name=='vision_encoder' else str(p),
                sess_options=opts,providers=['CPUExecutionProvider'])
        self.encoder=session('vision_encoder')
        self.emb=session('embed_tokens')
        self.decoder=session('decoder_model_merged')
        self.empty={x.name:np.empty((1,x.shape[1],0,x.shape[3]),np.float32)
                    for x in self.decoder.get_inputs() if x.name.startswith('past_key_values.')}
        self.mask=np.ones((1,1,512,512),dtype=bool)
        self.ids={(q,r):self.tokens(q,r) for q in QUESTIONS for r in PROMPTS}
        for q in QUESTIONS:assert self.ids[q,'neutral'].shape==self.ids[q,'skeptic'].shape

    def tokens(self,q,r):
        # Equivalent to the single unsplit global view in Idefics3Processor.
        img='<fake_token_around_image><global-img>'+'<image>'*64+'<fake_token_around_image>'
        txt='<|im_start|>User:'+img+PROMPTS[r]+' '+QUESTIONS[q]+'<end_of_utterance>\nAssistant:'
        ids=np.array([self.tok.encode(txt).ids],dtype='int64')
        assert (ids==49190).sum()==64
        return ids

    def image(self,img):
        a=Image.fromarray(img).resize((512,512),Image.Resampling.LANCZOS)
        x=np.asarray(a,dtype=np.float32)/np.float32(127.5)-1
        pix=np.ascontiguousarray(x.transpose(2,0,1)[None,None])
        return self.encoder.run(None,dict(pixel_values=pix,pixel_attention_mask=self.mask))[0]

    def read(self,v,q,r):
        ids=self.ids[q,r]
        x=self.emb.run(None,{'input_ids':ids})[0]
        assert v.shape==(1,64,x.shape[-1])
        x[ids==49190]=v[0]
        out=self.decoder.run(['logits'],dict(self.empty,inputs_embeds=x,
            attention_mask=np.ones_like(ids),position_ids=np.arange(ids.size,dtype='int64')[None]))[0]
        s=out[0,-1]
        assert np.isfinite(s).all()
        return float(s[9230])-float(s[2838])

if __name__=='__main__':
    import sys
    a=Reader(sys.argv[1])
    print([(t.name,t.type,t.shape) for t in a.encoder.get_inputs()])
    for i in range(3):
        start=time.perf_counter()
        v=a.image(np.full((512,512,3),128,dtype='uint8'))
        print('encoder',time.perf_counter()-start,v.shape)
        start=time.perf_counter()
        for q,r in a.ids:print(q,r,a.ids[q,r].size,a.read(v,q,r))
        print('four prompts',time.perf_counter()-start)
