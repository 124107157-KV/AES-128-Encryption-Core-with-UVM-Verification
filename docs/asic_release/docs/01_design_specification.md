# 01 | Design specification

## Scope and parameters

Top module: `aes`, source: `design/design.sv`. AES-128 encryption only; 128-bit block, 128-bit key, ten rounds. The design is round-iterative, not a fully pipelined multiple-block engine. No decryption, AES-192/256, cipher mode, authentication, key storage protection or host bus interface is claimed.

## Interface

| Signal | Direction | Width | Description |
|---|---|---:|---|
| clk | In | 1 | Rising-edge clock |
| nreset | In | 1 | Active-low synchronous reset |
| data_v_i | In | 1 | Request pulse when idle |
| data_i | In | 128 | Plaintext block |
| key_i | In | 128 | Encryption key |
| res_v_o | Out | 1 | Result-valid pulse |
| res_o | Out | 128 | Ciphertext, meaningful when valid |

The external interface has 388 signal bits. There is no ready/busy output. The caller must enforce the idle-only request contract and must not issue an overlapping request. Reset cancels an outstanding operation; it does not zeroize the key or datapath registers. Ciphertext is unspecified while `res_v_o=0`.

Byte 0 is represented in the least-significant eight bits. For conventional AES hexadecimal notation, reverse the byte order when loading the RTL interface and reverse the result for display. Independent known-answer vectors account for this convention.

## Architecture

```text
 plaintext --------------------+                    +--> res_o
                               v                    |
                         Initial AddRoundKey        |
                               |                    |
                         +-----v--------------------+---+
                         | 128-bit data state register  |
                         +------------------------------+
                               |                  ^
                           SubBytes               |
                               |                  |
                           ShiftRows              |
                               |                  |
                     MixColumns / final bypass    |
                               |                  |
                           AddRoundKey -----------+
                               ^
 key_i -> key selection -> key expansion -> key register
                                  ^
                               RCON state

 FSM: request acceptance, round sequencing, final-round control, result-valid
```

The combinational S-box uses a Boolean network (Boyar–Peralta style); there are 20 S-box uses in the iterative datapath and key expansion. Key expansion rotates and substitutes words and combines them with RCON and previous key words. Final round omits MixColumns. The RCON update is tailored to the AES round-constant sequence, not a general-purpose arbitrary-input GF(2^8) multiply-by-two interface.

## Register inventory

| State | Bits | Reset behavior |
|---|---:|---|
| data_q | 128 | Not reset; overwritten at launch |
| key_q | 128 | Not reset; overwritten at launch |
| key_rcon_q | 8 | Not reset; initialized by launch logic |
| fsm_q | 4 | Synchronously reset to idle |
| **Total** | **268** | 264 datapath bits intentionally unreset |

## Timing and transaction sequence

Let edge E0 be the idle rising edge accepting a request, with reset inactive. All state values described below are after the edge's register updates.

| Edge | State | Operation |
|---|---:|---|
| E0 | 1 | Initial AddRoundKey and key schedule initialization |
| E1–E9 | 2–10 | Nine regular AES rounds |
| E10 | 11 | Final AES round; res_v_o asserts |
| E11 | 0 | Result-valid sampled by synchronous consumer before state update; returns to idle |
| E12 | 1 or 0 | Earliest next acceptance, if requested |

At 50 ns clock period: result latency = 500 ns, minimum initiation interval = 600 ns, theoretical maximum throughput = 128 bits / 600 ns = 213.33 Mb/s. This is not a measured external system throughput. Actual gate delay is additional to the edge-aligned RTL observation.

## Requirements

See [verification plan](02_verification_plan.md) for traceable requirements. The binary-state proof establishes deterministic state after reset and launch under the stated contract, not behavior for overlapping requests or security zeroization.
