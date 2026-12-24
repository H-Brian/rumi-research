# The input files contain only command times, commands and a single initial pose.
using ActuatorID, TOML, LinearAlgebra
BLAS.set_num_threads(1)
const base = joinpath(@__DIR__, "cache", "actuatorid")
const work = joinpath(@__DIR__, "cache", "work")
const robot, jointdefs = load_arm(joinpath(base, "python", "actuatorid", "so101.toml"))
const names_ordered = [j["name"] for j in jointdefs]

function readfit(role)
    fit = TOML.parsefile(joinpath(base, "hardware", "logs_2026_12_15", "manual", role * ".toml"))
    byname = Dict(j["name"] => j for j in fit["joint"])
    joints = [byname[n] for n in names_ordered]
    params = [JointServo(; (Symbol(k) => Float64(v) for (k, v) in j
        if Symbol(k) in fieldnames(JointServo))...) for j in joints]
    ramp = Float64[get(j, "acceleration", Inf) for j in joints]
    return params, ramp
end

function runfile(name, params, ramp)
    lines = readlines(joinpath(work, name))
    q0 = parse.(Float64, split(first(lines), ','))
    mat = reduce(vcat, [permutedims(parse.(Float64, split(l, ','))) for l in lines[2:end]])
    @assert length(q0) == 6 && size(mat, 2) == 7
    t, u = mat[:, 1], mat[:, 2:7]
    run() = simulate_arm(robot, params, t, u; angles0=q0, hold=true,
                         solver=:semi_implicit, acceleration=ramp)
    sim = run()
    @assert all(isfinite, sim)
    # A warm replay. Exclude JIT and file access. Report median over files in Python.
    seconds = @elapsed check = run()
    @assert sim == check
    open(joinpath(work, name * ".out"), "w") do f
        println(f, seconds * 1000)
        for row in eachrow(sim)
            println(f, join(row, ','))
        end
    end
end

@assert Threads.nthreads() == 1
fits = Dict(k => readfit(k) for k in ["follower", "leader"])
for name in sort(readlines(joinpath(work, "jobs.txt")))
    runfile(name, fits[first(split(name, '_'))]...)
end
println("Completed ActuatorID v", pkgversion(ActuatorID), " under Julia ", VERSION)
