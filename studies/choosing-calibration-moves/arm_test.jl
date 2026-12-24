# A second, coupled test plant. Contains no hardware controller or serial writes.
using ActuatorID, LinearAlgebra, TOML, Random
BLAS.set_num_threads(1)
const base = joinpath(@__DIR__, "cache", "actuatorid")
const robot, defs = load_arm(joinpath(base, "python", "actuatorid", "so101.toml"))
const jointnames = [j["name"] for j in defs]
const unit = 2π / 4096
const modes = [0.10, -0.15, 0.30, -0.45, 0.085, -0.225, 0.365, -0.485]
const poses = [[2047, 1400, 2500, 2047, 2047, 2047],
               [2047, 1700, 2200, 2047, 2047, 2047],
               [2500, 1400, 2300, 2300, 2047, 2047]]
const origin = [2048, 2048, 2048, 2048, 2048, 1426]

function template(role)
    path = joinpath(base, "hardware", "logs_2026_12_15", "manual", role*".toml")
    named = Dict(j["name"] => j for j in TOML.parsefile(path)["joint"])
    return [named[n] for n in jointnames]
end

function servo(rng, j)
    # Multiplicative perturbations to drive, inertia, gain and resistance.
    value(k) = k == :delay ? clamp(j["delay"] + .004*rand(rng) - .002, 0., .05) :
        Float64(j[string(k)])*exp(.4*rand(rng)-.2)
    return JointServo(; (k => value(k) for k in fieldnames(JointServo))...)
end

function trace!(io, params, q, fast, id, j)
    a = 25400 * unit .* ifelse.(fast, 100., 1.)
    t = collect(0.:.002:.5)
    u = repeat(q', length(t), 1)
    parts = Float64[]
    for amplitude in modes
        # Settle independently from the same initial state. At t=.25 change one goal.
        u[126:end, j] .= q[j] + amplitude
        response = simulate_arm(robot, params, t, u; angles0=q, hold=true,
            solver=:semi_implicit, acceleration=a)
        @assert all(isfinite, response)
        before = round(response[126, j] / unit)
        samples = round.(response[131:5:251, j] ./ unit)
        append!(parts, sign(amplitude) .* (samples .- before) .* unit)
    end
    @assert length(parts) == 200
    println(io, id, ",", j, ",", Int(fast[j]), ",", join(parts, ','))
end

function main()
    @assert Threads.nthreads() == 1
    @assert isfile(joinpath(@__DIR__, "out", "locked.json"))
    rng = MersenneTwister(24122504)
    id = 0
    open(joinpath(@__DIR__, "cache", "arms.csv"), "w") do io
        for role in ("leader", "follower"), pose in poses
            tpl = template(role)
            q = (pose .- origin) .* unit
            flags = hcat([randperm(rng, 16) .<= 8 for _ in 1:6]...)
            for draw in 1:16
                id += 1
                params = [servo(rng, j) for j in tpl]
                for j in 1:6
                    trace!(io, params, q, flags[draw, :], id, j)
                end
            end
            println("Completed ", id, " variants")
            flush(stdout)
        end
    end
    println("Julia ", VERSION, " ActuatorID ", pkgversion(ActuatorID))
end
main()
