# Replaying the release

Use Linux, Python 3.10+, Git, a C++ compiler, CMake and Poppler pdftotext. Start from this branch, including its Phase 9 parent. The repository works offline for recomputing reported endpoints. The inference replay additionally needs two GGUF models and llama.cpp. Use fresh run directories. The published responses and token IDs are the authoritative observations for this hardware/build. Preserve a failed attempt under its own run ID before a retry.

## Recompute from recorded outputs

From the repository root run

```sh
python3 rsi/evaluation/check_oracles.py
python3 rsi/evaluation/verify_release.py
git bundle verify rsi/runs/pilot-2/scientific-plans.bundle
python3 rsi/evaluation/summary.py rsi/runs/pilot-2 rsi/runs/open-1 rsi/runs/exact-1 /tmp/rsi-summary-replay
diff -u rsi/reports/summary.json /tmp/rsi-summary-replay/summary.json
rsi/harness/baseline/materialize.sh /tmp/rsi-original-h0
(cd /tmp/rsi-original-h0 && python3 reports/replay_fixture.py)
```

For H1, clone the bundle and inspect the <task>-trial and <task>-kept branches. The base commit is the first draft. Both successful and discarded plan texts remain in Git. H2 parent indices and selected nodes are in its per-task answer JSON. H3 source/flow inspiration and complete native control commands are under harness/vpr_evolve_inspired and reports/vpr-*.json.

## Reproduce model runs

The generator is the official Qwen2.5-1.5B-Instruct Q4_K_M GGUF at revision 91cad51170dc346986eccefdc2dd33a9da36ead9. The reviewer is Gemma-2-2B-IT Q4_K_M from bartowski at 855f67caed130e1befc571b52bd181be2e858883. Verify file hashes against evaluation/policy.json. Build llama-server at the commit in reports/sources.json. [Generator weights](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/91cad51170dc346986eccefdc2dd33a9da36ead9) · [Reviewer weights](https://huggingface.co/bartowski/gemma-2-2b-it-GGUF/tree/855f67caed130e1befc571b52bd181be2e858883) · [Inference engine](https://github.com/ggml-org/llama.cpp/tree/74d4f5b041ad837153b0e90fc864b8290e01d8d5)

```sh
cmake -S llama.cpp -B llama.cpp/build -DGGML_NATIVE=ON -DGGML_OPENMP=ON -DLLAMA_CURL=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_SERVER=ON -DCMAKE_BUILD_TYPE=Release
cmake --build llama.cpp/build --target llama-server -j 12
rsi/evaluation/serve.sh llama.cpp/build/bin/llama-server /path/to/policy.gguf
```

Run the following commands in a second terminal. Fetch each versioned PDF in reports/sources.json to /tmp/rsi-papers/<arXiv-version>.pdf. open_study.py checks the two full-text retrieval inputs. Both feedback and state hashes are recorded before test dispatch.

```sh
python3 rsi/evaluation/pilot.py train /tmp/rsi-core
python3 rsi/evaluation/pilot.py test /tmp/rsi-core --selector locked-v1
python3 rsi/evaluation/open_study.py /tmp/rsi-core /tmp/rsi-open /tmp/rsi-papers
python3 rsi/evaluation/exact_cost.py /tmp/rsi-core /tmp/rsi-exact
python3 rsi/harness/rrsi/upstream_replay.py /path/to/pinned-rrsi /tmp/rsi-core
```

Launch four independent local review servers with the reviewer file on ports 18760–18763. Use context 4096, one slot, eight threads on the first server and four on the other three. The original affinities were 44–51, 56–59, 60–63 and 64–67. No worker exposes a research shell to the model. A machine with different CPU IDs can remap affinities and must report the change. Once each server's /health endpoint is ready, run

```sh
python3 rsi/evaluation/review.py /tmp/rsi-core
python3 rsi/evaluation/review.py /tmp/rsi-open
python3 rsi/evaluation/calibrate_reviewer.py /tmp/rsi-review-controls.json
python3 rsi/evaluation/blind_export.py /tmp/rsi-open /tmp/rsi-review-forms.jsonl
python3 rsi/evaluation/summary.py /tmp/rsi-core /tmp/rsi-open /tmp/rsi-exact /tmp/rsi-new-summary
```

The VPR replay uses a VTR 9 installation with bin/vpr and source/vtr_flow. Its input hashes are in both receipts. Supply a fresh output directory to preserve the .net, .place, .route and timing reports. It uses the distinct tseng 2D benchmark.

```sh
python3 rsi/harness/vpr_evolve_inspired/native_probe.py /path/to/native-v9.0.0 /tmp/rsi-native-replay
```

Review keys and output maps are operator-side artifacts. Give a new research worker only its packet and intended harness. Public release of the answer keys makes a new protected cohort necessary for future interactive evolvers with repository access.
