# Independent release audit

An AI reviewer that had not written the code read it, ran it against throwaway data and looked for false claims. It was not a human or an outside company. It found 15 problems. All are fixed; tests are in `tests/api/test_audit.py` unless another place is named.

| # | Severity | Finding | Fix and evidence |
|---|---|---|---|
| 1 | High | Deleting an account during a render stopped the render worker for everyone | Worker survives, leftovers are removed. `test_account_deleted_during_a_render` |
| 2 | High | Daily production stalled for good after about 150 episodes | Closeness is measured against the last 60 episodes, exact repeats against all. Every round uses a new seed, and a day without ideas closes. `test_a_day_without_ideas_closes`, long-run simulation in TEST_REPORT.md |
| 3 | High | A cancelled render could stay queued forever | `test_cancelled_render_that_fails_is_cancelled` |
| 4 | High | A public episode could reveal the id of someone's private episode | Compared with public and own episodes only, and hidden from visitors. `test_private_ids_do_not_leak` |
| 5 | Medium | The daily producer gave server secrets to the AI writer process | `test_producer_hides_server_secrets` |
| 6 | Medium | The animatic check ran without the renderer's isolation | Same isolated path as the final render. `test_animatic_uses_the_isolated_renderer` |
| 7 | Medium | Approved server episodes never appeared on the website | The library asks the server, and `/shared` plays them. Browser test "render" |
| 8 | Medium | A deleted episode could not be made again | `test_deleted_episode_can_be_made_again` |
| 9 | Medium | `produce-day` ignored Ctrl-C and changed the saved settings | Stops and can be continued. `test_one_run_settings_are_not_saved` |
| 10 | Medium | Exports used up the render quota and had none of their own | `test_exports_have_their_own_quota` |
| 11 | Medium | Docker settings did not reach the containers; a documented command failed | Compose file, Dockerfile and guide corrected. Both images build, start and render a clip in CI (`tests/containers.py`) |
| 12 | Medium | Three planned restarts failed a healthy render | `test_restarts_do_not_use_up_attempts` |
| 13 | Low | Registering a finished episode did not check its owner | Owner check and longer ids. `test_an_episode_id_cannot_be_taken_over` |
| 14 | Low | "Save to account" always created a new project | Updates the same project and reports conflicts. Browser test "render" |
| 15 | Low | Reused frames ignored lighting changes; old working files stayed; a retention setting did nothing | Frame key covers light, sky and colours. Working files are swept after a day. The setting is gone: finished videos are never deleted automatically |

While fixing these, one more turned up: cancelling and resubmitting a render did not count towards the daily limit. Fixed, `test_resubmitting_counts_towards_the_day`.

**Checked and found sound:** access control, path traversal, private media, input validation, body limits, password and session storage, job claiming and crash recovery, tracked files (no secrets), and the counts claimed in the documents.

**Not covered by the audit:** macOS, live AI providers, and the animation maths. PostgreSQL and the container images were checked afterwards in CI.
