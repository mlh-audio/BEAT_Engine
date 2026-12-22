# Wie viele Metal-Warteschlangen verträgt ein Prozess, und was hält sie fest? Siehe entscheidungen/004-warteschlangen.md.
# Nur auf dem Mac, nie neben einem anderen Metal-Lauf. Jede Variante in einem eigenen Prozess:
#
#   for v in neu geleert dauerhaft; do
#     julia -t 4 --startup-file=no --project=src/beat_engine/julia_metal docs/metal-umbau/warteschlangen-probe.jl $v
#   done
#
# neu        je Runde eine neue Task, wie start_sweep_assembly_pipeline
# geleert    ebenso, danach den Eintrag in Metal.MTL.last_committed_per_queue löschen
# dauerhaft  alle Runden in einer einzigen Task (die vorgeschlagene Abhilfe)
using Metal

const ROUNDS = 1500
const TABLE = Metal.MTL.last_committed_per_queue

function work()
    a = Metal.zeros(Float32, 1024)
    a .+= 1.0f0
    Metal.synchronize()
    Metal.unsafe_free!(a)
    return nothing
end

function clear_entry!()
    key = pointer(Metal.global_queue(Metal.device()).queue)
    lock(() -> delete!(TABLE, key), Metal.MTL.last_committed_lock)
    return nothing
end

function run_rounds(variant)
    requests, answers = Channel{Int}(1), Channel{Any}(1)
    variant == "dauerhaft" && Threads.@spawn for _ in requests
        put!(answers, try work() catch exception; exception end)
    end
    for round in 1:ROUNDS
        try
            if variant == "dauerhaft"
                put!(requests, round)
                answer = take!(answers)
                answer === nothing || throw(answer)
            else
                wait(Threads.@spawn (work(); variant == "geleert" && clear_entry!()))
            end
        catch exception
            println("$variant: Abbruch in Runde $round, $(length(TABLE)) Einträge: ", first(sprint(showerror, exception), 300))
            return
        end
        round % 10 == 0 && GC.gc(true)
    end
    println("$variant: $ROUNDS Runden ohne Fehler, $(length(TABLE)) Einträge")
end

variant = get(ARGS, 1, "")
variant in ("neu", "geleert", "dauerhaft") || error("Aufruf: warteschlangen-probe.jl neu|geleert|dauerhaft")
run_rounds(variant)
