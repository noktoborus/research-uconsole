# pipewire-rs

Files of the crate `pipewire` 0.9.2 (https://gitlab.freedesktop.org/pipewire/pipewire-rs),
taken on 2026-11-13 from https://crates.io/api/v1/crates/pipewire/0.9.2/download.
The path in the crate is in the table.

| file | path | what |
|---|---|---|
| stream-mod.rs | src/stream/mod.rs | `Stream::set_control()`, line 215: calls `pw_stream_set_control` with no 0 at the end of the variadic list; `Stream::as_raw_ptr()`, line 64 |
