Base: https://github.com/majd/ipatool/tree/c06da8805a2093484781bdcf39d9995a6362b530 (v2.8.1 plus subsequent upstream fixes).
Retained: pkg/, internal/, module files and LICENSE.

Synced on 2026-12-15. See ../upstream.json for the reviewed revision.

The parallel download fixture synchronizes handler access and records requests
at client dispatch. A cancelled range can arrive at the test server after the
single-stream fallback. Assertions still check the final request, validator and
complete file contents. CheckStoreUpstream.py retains this fixture only for the
reviewed upstream test digest. The artwork test uses a panghu fixture.

Pastel adds pkg/appstore/pastel_native.go. It separates preparation from
local finalization, keeping original Apple authentication and packaging logic.
Metadata travels as a binary plist inside the opaque JSON payload, preserving
integer/date/data types. Local finalization writes metadata and licenses in
one patch pass, retaining the raw archive even when its path is the output path
plus `.tmp`. Account metadata normalization remains a separate helper step.

NativeDownloadPlan contains account-specific authorization data. Pass it through
private pipes/in memory; never persist it unencrypted or include it in logs.
Review this adapter and deferred changes when updating the upstream revision.
