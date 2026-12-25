set -eu
for seed in 17 29 43; do
    "${PYTHON:-python}" run.py "$seed" >"work/$seed.log" 2>&1 &
    jobs_list="${jobs_list:-} $!"
done
failed=0
for worker in $jobs_list; do wait "$worker" || failed=1; done
cat work/17.log work/29.log work/43.log
exit "$failed"
