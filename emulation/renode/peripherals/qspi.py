"""Minimal nRF52840 QSPI register shim used by the boot proof-of-concept.

The real chip has a full QSPI NOR controller for the Zetta ZD25WQ80C (1 MiB).
This shim only makes the early driver probe complete by raising EVENTS_READY
after activate/custom-instruction writes, so bring-up can proceed to the next
missing peripheral.  It is intentionally not a storage model yet.
"""

if request.IsInit:
    regs = {}
    ev_ready = 0

if request.IsRead:
    off = request.Offset
    if off == 0x100:
        val = ev_ready
        ev_ready = 0
    else:
        val = regs.get(off, 0)
    request.Value = val
elif request.IsWrite:
    off = request.Offset
    val = request.Value
    regs[off] = val
    if off in (0x000, 0x004, 0x008, 0x00C, 0x634):
        ev_ready = 1
