# Pastel Store Helper

The helper uses the vendored ipatool source under `StoreHelper/ipatool`.
`upstream.json` pins revision `c06da8805a20` following v2.8.1. This includes
structured login errors, bounded authentication asset requests and the terms
acceptance HTTP 401 refresh signal.

Rebuild the executable shipped with Xcode after changing this directory:

```sh
PASTEL_GO=/path/to/go sh Scripts/BuildStoreHelper.sh
```

Run that command from the repository root. It updates `node/bin/store-helper.gz`
for macOS 15.0+ arm64. The fork pins the C compilation and linker deployment
target to 15.0 and rejects a rebuilt binary requiring a newer OS. Do not copy
the upstream prebuilt helper without rebuilding and checking its minimum OS. Xcode's existing bundle phase decompresses and signs this
archive; changing Go sources alone does not update the shipped executable.

`Scripts/StoreHelperGo.py` checks the module directory resolved by Go, the
pinned revision and the SHA-256 of the reviewed range reader. This source sets
the public restore-image User-Agent on both the probe and subsequent requests.
Use the wrapper when building or testing. It includes the fork's asset tests
through a temporary Go overlay. Review these checks with each dependency update.

The macOS version named in asset errors identifies the emulated framework
profile. It does not change this fork's macOS 15.0 minimum host requirement.

The stdin JSON request carries `sessionKey` (base64, 32 bytes), supplied by
Pastel's existing Keychain-backed encryption vault. Device state and
account-scoped cookies are AES-GCM encrypted under
`$IPA_SESSION_DIR/store-auth/`. Without that override, the path is
`~/Library/Application Support/IPA Download/sessions/store-auth/` on macOS.
Passwords are never persisted by the helper. Cookie state is saved even when
login returns a 2FA challenge, so the next process can continue verification.
State files use atomic replacement and mode 0600 inside a mode 0700 directory.
A lock per device protects login and commerce authorization. Native downloads
use `prepareNative`: the helper returns a signed URL and private authorization
payload, saves state and exits before any file transfer. `finalizeNative` only
rewrites the local IPA, does not acquire the authentication lock, and exits if
its owning app disappears. Legacy CLI `download` remains available and releases
the lock before transfer. The `kbsync-v1` proof cache remains encrypted.

Swift owns a cancellation-aware authentication queue (one), file-transfer queue
(1–10, default three) and packaging queue (one). `URLSession` streams to a durable raw archive,
using Range/If-Range, bounded network retries and a single signed-URL refresh.
It verifies the checksum, packages locally, then atomically publishes the IPA.
No Node or Go process stays alive for the main file transfer. Node remains a
compatibility adapter for Apple sessions, free-license confirmation and catalog
queries; its final preparation response is private IPC, never a task log.

An explicit `ErrInvalidAuthCode` maps to `AUTH_CODE_INVALID`. Structured
credential rejection (`ErrInvalidCredentials` or `-5000`) without a code is labeled
`INVALID_CREDENTIALS`. When a code was submitted, the same response cannot tell
which part was rejected and is labeled `AUTH_VERIFICATION_FAILED`. An explicit
upstream challenge is `AUTH_CODE_REQUIRED`; protocol/transport/storage errors
are not treated as 2FA. The upstream Configurator challenge itself still does
not prove that the password is correct.

Checks:

```sh
MACOSX_DEPLOYMENT_TARGET=15.0 python3 Scripts/StoreHelperGo.py test -mod=readonly -race ./...
python3 Scripts/StoreHelperGo.py --upstream test -mod=readonly -race ./internal/sap/assets
```

Optional cold preparation check from the repository root. It reads the public
image from Apple and verifies the resources independently of local account state
and the existing asset cache.

```sh
PASTEL_TEST_APPLE_ASSETS=1 python3 Scripts/StoreHelperGo.py --upstream test \
  -mod=readonly ./internal/sap/assets -run '^TestPanghuLiveAssets$' -v -count=1 -timeout 12m
```

Real-account login, code delivery, and an authorized IPA download still require
manual verification against Apple's service. Unit tests use synthetic responses
and never read the user's saved Apple credentials.


Managed downloads use a stable, account-scoped `.pastel-partials/<task hash>`
workspace beneath the download folder. Preparation pins the external version.
Pause retains downloaded bytes; cancellation removes the workspace only after
its writer stops. Existing helper partial files are migrated on first resume.
The journal stores credential-free configuration and progress. Running tasks
resume on relaunch; manually paused tasks remain paused. Generation IDs reject
late events, and an immediate resume waits until the cancelled writer closes.

Checks (repository root):

```sh
python3 Scripts/Tests/NativeDownloadTests.py
python3 Scripts/Tests/DownloadResumeTests.py
```

## Upstream monitoring

`upstream.json` records the exact base, applied patches and reviewed head. See
`ipatool/PASTEL-PATCH.md` for the native download adapter and test patches.
`.github/workflows/store-upstream.yml` checks the latest release and main branch
every twelve hours (or manually). A changed head is staged in a disposable CI
checkout. The monitor retains the patched parallel download fixture only when
the candidate test matches its reviewed upstream SHA-256. Changed upstream tests
run as supplied. Check the Actions summary for the diff and validation result.
With Issues enabled, the monitor also opens one review issue per revision.
Disabling Issues does not suppress compatibility or API failures. GitHub Actions
must be enabled and the workflow must be pushed to the default branch before
scheduling takes effect. Notification
delivery follows the maintainer's GitHub notification preferences.

The monitor never changes installed components, merges changes, or publishes a
release. Passing fixture tests cannot verify real Apple login, 2FA delivery or
account licensing. After review and an authorized real-account smoke test,
update the manifest and source digest, rebuild `node/bin/store-helper.gz`, and
package the arm64 DMG with `Scripts/BuildAdHocDMG.sh`. The fork's release
workflow publishes that DMG when a release tag is pushed.

Read-only local check:

```sh
python3 Scripts/CheckStoreUpstream.py
```

Use `GH_TOKEN` when API rate limiting requires authentication. `--stage` replaces
the vendored source with a candidate and is intended for disposable CI checkouts.
