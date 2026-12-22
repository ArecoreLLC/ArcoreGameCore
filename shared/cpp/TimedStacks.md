# Timed stacks — 0.2.0

Header-only C++14, independent of engine and damage rules. Add refreshes a shared expiry, clamps to the supplied positive cap, and starts at one after expiry. Count is a pure query over [last mutation, expiry). Consume returns the live count exactly once. Invalid/nonfinite/backwards mutation times, nonpositive durations/caps and overflow leave state untouched. Reset starts a fresh simulation clock. Pass consistent double-precision simulation seconds; paused clocks freeze expiry. Caller owns synchronization and cap policy.

Scrapshift Arena uses this for saw-applied conductive stacks consumed by arc attacks. Damage, chain targets and effects remain in the game. Tests cover cap, refresh, exact expiry, invalid inputs, overflow, consume and reset; listed tests alone are not execution evidence.

Compile `tests/TimedStacksTest.cpp` with C++14 and assertions enabled, then execute it. Unreal consumer automation is `Scrapshift.TimedStacks`.

## Remaining time in 0.2.0

The new pure query Remaining(now) returns the seconds until expiry for a live stack. It returns zero before the last mutation, on expiry, after consume or reset, and for an invalid clock. Reading future time leaves earlier valid mutations available. Callers choose what to display. Existing count and mutation semantics are unchanged.

The reuse review keeps the clock and expiry in this engine-neutral header. A synthetic quarter-second combo and a refreshed sixty-second effect exercise the same query as the arena's charge meter. The caller owns network clock synchronization.
