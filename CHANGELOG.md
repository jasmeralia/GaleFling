# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed
- **Credential import no longer crashes on malformed JSON.** A section present with the wrong type (e.g. `"meta": "oops"` instead of an object) or a field with the wrong type (e.g. a number where a string was expected) previously raised an unhandled `AttributeError` from inside `import_credentials()`, crashing the Setup Wizard or Settings dialog instead of showing "Import Failed." Now reported as a graceful error or skip, same as any other incomplete section. Diagnostic logging for skipped sections now also records which required field *names* (never values) were missing, safe to appear in an uploaded/emailed log. See `docs/CREDENTIALS.md#malformed-input`.
- **WebView session-token injection checks the configured host safely:** the host is normalized to lowercase and matched only as an exact hostname or dot-delimited subdomain before GaleFling writes the imported token to local storage.
- **Unknown or removed platform accounts are ignored:** only accounts whose platform is still registered are used to decide whether setup is needed or to build post targets.
- **WebView cookie export excludes lookalike domains:** cookie rows match only the configured host or a dot-delimited subdomain.
- WebView cookie export warns and writes nothing when every read fails. Partial exports name the accounts whose cookies could not be read.
- **Reset Configuration explains that it deletes all stored WebView sessions, including sessions from removed platforms.**
- Reset Configuration reports any WebView profile directories it could not delete.
- The unit suite redirects application data and profile paths to pytest temporary directories and blocks writes to the operator's login settings.

### Removed
- **Snapchat support and test credential export:** Snapchat, its video-only image capability, image-to-video conversion path, and platform-specific media controls have been removed. The Settings action that exported live credentials for functional tests has also been removed; configure test credentials through the existing local `tests/functional/.env` workflow. Any existing Snapchat account entry and WebView session data stay on disk and are ignored until **Settings > Reset Configuration** is used.

### Added
- **Scheduled posts:** The composer now has a 30×30 calendar control beside the enlarged emoji picker for scheduling Twitter, Bluesky, Instagram, Threads, and Facebook Page posts at least five minutes ahead. A SQLite queue owns durable copies of source and processed media; **Scheduled → View Scheduled Posts…** supports review, edit, and cancellation. The app polls due items while running, recovers interrupted work, and asks what to do with missed items on the next launch without auto-posting anything left undecided. New Startup settings can launch GaleFling after login in the main window or minimized to a new system tray menu. Failed scheduled items produce a clickable consolidated system notification and an SMTP email when configured. See `docs/SCHEDULING.md`.
- **SMTP credential import and email notification setup, ahead of the scheduling feature that will use it:** GaleFling can now import SMTP sending credentials (host, port, username, app password) the same way as Meta/Twitter/AWS — via credential import JSON, a new `smtp` section — and Rin can set the address that should receive notifications via a new Setup Wizard field or Settings → Advanced → Email Notifications, which also has a "Test Connection" button that always sends a real test email to prove both authentication and delivery, not just login. Nothing sends a real notification yet (scheduling itself isn't implemented), but the whole credential/settings path is in place for when it is. See `docs/EMAIL_NOTIFICATIONS.md` and `docs/plans/SCHEDULING.md#email-configuration`. Functional test coverage in `tests/functional/test_smtp.py` covers bad-credential rejection and unreachable-host handling (non-mutating) plus a real send-and-deliver check (mutating, one email per run).
- **Setup wizard: per-platform Meta steps with tester-invite links, and a completed Twitter PIN-flow walkthrough:** the wizard's single bundled "Meta" step is now three steps — Threads, Instagram, Facebook Page — each with its own account rows and a link to where that account accepts this app's Tester invitation (Threads: `threads.com/settings/website_permissions`; Instagram: `instagram.com/accounts/manage_access`; Facebook Page uses a different, non-self-service mechanism and is described in text instead). Until an account accepts that invite, its Connect attempt fails with "Insufficient developer role" — a failure the wizard gave no indication of before. The Twitter step's PIN-flow hint now also explains what happens between clicking "Start PIN Flow" and "Complete PIN": Twitter's authorization page opens, **Authorize app** displays a 7-digit PIN, and that PIN is what belongs in the PIN field. See `docs/platforms/META_APPS.md#tester-roles-while-apps-are-in-development` and `docs/platforms/TWITTER.md`.
- **Emoji Picker:** Added a searchable, category-based emoji picker to the post composer, with recently used emoji saved between sessions.
- **Facebook Page mutating tests now prove the artifact exists on the platform:** each mutating test reads the published object back off Graph and asserts it carries the run's tag and exactly the expected attachments, completing artifact verification across all five API platforms. Facebook needed a distinction the others did not: a text or photo post returns a feed post ID (`{page_id}_{post_id}`) while a video upload returns a bare object ID — the two are different node types with different fields, and Graph rejects a union of them (asking a page post for `description` fails with `(#12) deprecate_post_aggregated_fields_for_attachement is deprecated`). The field set is chosen from the ID shape, reusing the distinction `_facebook_post_id()` already encodes. Multi-photo posts report a single `album` attachment carrying per-item types on `subattachments`, mirroring Threads and Instagram carousels. Also worth knowing: `GET /{page_id}/feed` is refused for this token despite `pages_read_engagement` being granted, while reading a specific post by ID succeeds — so the check reads the artifact directly rather than listing the feed.
- **Instagram mutating tests now prove the media exists on the platform, and its cleanup limit is documented:** each mutating test reads the media object back off Graph and asserts it carries the run's tag and exactly the expected content, counting carousel attachments from the `children` edge. The live run also settled a question that had never been asked: **Instagram media cannot be deleted on the API setup GaleFling uses.** Deleting IG media requires *Instagram API with Facebook Login* on `graph.facebook.com` with `instagram_manage_contents`; GaleFling uses *Instagram API with Instagram Login* on `graph.instagram.com`, which Meta's IG Media reference supports for reading but not deleting ("This api only supports Instagram API with Facebook login only"). No scope or re-minted token changes this, so every mutating Instagram run leaves five posts for manual removal — now reported per artifact with tag and permalink, and recorded in the ledger, instead of being swallowed. Documented in `docs/platforms/INSTAGRAM.md`.
- **Threads mutating tests now prove the post exists on the platform:** each mutating test reads the media object back off Graph and asserts it carries the run's tag and exactly the expected media. A carousel reports `CAROUSEL_ALBUM` at the top level and carries the real per-item types on its `children` edge, so attachments are counted from the children rather than the parent's own `media_type`. Also corrects an assumption in the delete helpers for all three Meta platforms: **Graph answers a missing object with HTTP 400 / code 100, not 404**, so the "already gone" branch keyed on 404 was dead code. There is now deliberately no "already gone" mapping for Graph — code 100's own message is *"does not exist, cannot be loaded due to missing permissions, or does not support this operation"*, one status covering three very different causes, and reporting that as benign would disguise a delete broken by a missing scope.
- **Bluesky mutating tests now prove the post exists on the platform:** as with Twitter below, each mutating test reads the record back and asserts it carries the run's tag and exactly the expected media. Reads go through `get_posts()` — the hydrated `app.bsky.feed.getPosts` view — rather than `getRecord`, because only the hydrated view resolves the embed, so media is asserted from what the network serves rather than from what we asked it to store; media kind is matched on the embed's `py_type` discriminator so an unrecognised embed reports as unexpected instead of silently counting as no media. The AppView indexes asynchronously, so the helper retries for ~8s before failing. The URL-facet test additionally asserts the link facet reached the published record — `detect_urls()` building a facet locally was never evidence that Bluesky stored one.
- **Twitter mutating tests now prove the tweet exists on the platform:** they previously asserted only `result.success` and that an ID came back — the adapter reporting on itself. Each mutating test now reads the tweet back via `get_tweets()` and asserts it carries the run's tag and exactly the expected media (`photo`, `photo`+`photo`, `video`, or none), which is the standing lesson from task #166. The reason this was not done sooner is a trap worth naming: **tweepy's read methods default to `user_auth=False`**, authenticating with an OAuth 2.0 app-only bearer token, while GaleFling's Twitter client is built from OAuth 1.0a credentials and carries no bearer token — so the default returns a 401 that reads as "tweet lookup is not available on your access tier". Passing `user_auth=True` makes the same call succeed. Write methods (`create_tweet`, `delete_tweet`) already default to `True`, which is why posting worked while a naive read did not. Recorded in `docs/testing/FUNCTIONAL_TESTING.md` for whoever adds the equivalent check to Bluesky, Instagram, Threads or Facebook Page, which still assert on adapter return values alone.
- **API mutating tests can leave their posts up for inspection:** Twitter, Bluesky, Instagram, Threads and Facebook Page mutating tests deleted every post the moment their assertions passed, which destroyed the only evidence the post was ever created — and a probe against an already-deleted post answers "not found", indistinguishable from a real measurement failure. `make test-functional-mutating-leave-up` (or `--leave-mutating-artifacts` / `GALEFLING_LEAVE_MUTATING_ARTIFACTS=1`) suppresses the delete instead. Deletion remains the default, so an unattended run still does not litter the account. Cleanup now runs through one shared helper in `tests/functional/functional_cleanup.py` rather than five per-file delete calls, and reports the outcome in three distinct forms — deleted / already gone / **delete FAILED** — so a delete that quietly stopped working is visible in scrollback instead of being swallowed. The tag and the permalink print as separate lines, tag first, so a platform that reports no URL cannot suppress the one handle the operator has for finding the post by hand; both survive pytest's output capture on a passing test. Artifacts left live are appended to a gitignored `tests/functional/.artifacts.jsonl` ledger using the record shape task #420 specifies, so the API and WebView sides can share one cleanup consumer. No credential values reach the logs or the ledger: a failed delete is reported by HTTP status or exception class name, never by exception message, because a `requests` or `tweepy` error renders the request URL and for the Graph platforms that URL carries `access_token`. See `docs/testing/FUNCTIONAL_TESTING.md`.
- **Fansly media permissions are set for open access:** `FanslyPlatform.apply_media_permissions()` clears **Require Subscription** (which Fansly checks by default) and sets **Require Follow** in the Upload media modal, leaving Advanced Permissions and Require Purchase as found. The controls are Angular `<app-xd-checkbox>` components rather than real checkboxes — state is the `selected` class on an inner `div` — so rows are matched by exact label text and the result is read back rather than assumed.
- **Documented that GaleFling posts are never paywalled:** the same post goes to platforms with no paywall concept, so gating it on one destination leaves audiences seeing different things. Where a platform offers the controls, GaleFling sets them for open access — on Fansly, media uploads clear **Require Subscription** (checked by default) and set **Require Follow** instead; on OnlyFans, posts are never pay-per-view. Recorded in `README.md` for users and as a Critical Convention in `AGENTS.md`, with the Fansly specifics in `docs/platforms/FANSLY.md`.
- **Media can be attached through Chromium's file picker:** `BaseWebViewPlatform` gained `stage_media_for_picker()` / `open_media_picker()`, and `_LoggingWebEnginePage` now overrides `chooseFiles()` to satisfy a page's picker from the staged selection. The page receives a genuine `change` event with a real `File`, which is what site uploaders expect. Writing to the input directly is not sufficient on its own for Fansly — its composer ignores a picker-supplied selection as thoroughly as a synthetic `DataTransfer` — so Fansly attaches media by driving its own dropdown (image icon → **Upload New** → **Upload media** modal), which puts Fansly's uploader in the call stack and consumes the staged selection. Chromium refuses to open a picker without user activation, so a trusted gesture must precede it; in the application that is the user's own click. With nothing staged the override falls through to the native dialog, so opening a picker by hand still behaves normally.
- **Fansly functional coverage:** connection/session tests, a composer-elements test, a mutating text post, and mutating **image and video posts** that drive Fansly's own upload flow and prove the published post contains the attachment. Video clears the submit control's `disabled` state in ~5 s for a short clip — the same figure as an image — and renders in the feed as poster `img` elements with no `<video>` until playback, so the media check accepts either. `_attach_media()` and `_media_attachment_state()` moved from `FetLifePlatform` to `BaseWebViewPlatform` so both platforms share one implementation instead of a copy.
- **Blocking modal dismissal:** `BaseWebViewPlatform.dismiss_blocking_overlay()` clears a greeting dialog that covers the composer, called from the shipped load path. Platforms opt in with `BLOCKING_OVERLAY_SELECTOR` and, optionally, `BLOCKING_OVERLAY_DISMISS_LABELS` — the exact labels of the dialog's decline control. Fansly declares both: it greets a session with **Enable Push Notifications** behind a full-page backdrop, and declines it via **Maybe Later**. Labels are matched **exactly**, never as substrings, because these prompts place the affirmative button directly beside the decline one — on Fansly, 41px apart. When no declared label is present it falls back to clicking the backdrop itself, which cannot land on a control inside the dialog.
- **FetLife media upload is now functionally tested end to end:** new mutating tests upload a real picture and a real video and prove the post exists before passing — the picture via its permalink and caption, the video by polling the account's gallery (clicking **Upload Your Video** does not navigate; FetLife transcodes in place, so the composer URL never changes). Deletion is left to the operator: FetLife's delete control is JavaScript-bound with no declarative endpoint, so each run prints the tag to remove. `FetLifePlatform` gained `_inject_media_caption()` for `picture[caption]` / `video[description]` / `video[title]`.
- **FetLife media attach in the platform adapter:** `FetLifePlatform` gained `_attach_media()`, `_media_attachment_state()`, and `_certify_upload_consent()`, so the picture and video upload composers are driven by shipped code rather than by a test-only helper. Nothing calls them outside the functional suite yet — wiring media upload into the post flow is tracked as task #417 Level B, and should override `QWebEnginePage.chooseFiles()` rather than extend the current base64 attach, which inlines the file into a script and so only suits small media.
- **Meta app setup documentation:** `docs/platforms/META_APPS.md` covers what is shared across the three Meta apps — which App ID each platform needs (Threads and Instagram use use-case-scoped IDs; Facebook uses the top-level one), where each platform's redirect URI is registered, how tester roles work while apps are in Development mode, why webhooks are unnecessary, and how Meta's permission dependencies can reject an authorize request over a scope that was never requested. Per-platform troubleshooting tables gained rows for `Invalid platform app`, `Insufficient developer role`, and `Invalid Scopes`.
- **OnlyFans session import:** OnlyFans gates its login form with reCAPTCHA Enterprise, which rejects GaleFling's embedded browser regardless of credentials. Log in with a normal browser instead, export the session with the OF-DL Auth Helper extension, and import the resulting `auth.json` via **Settings > Accounts > OnlyFans > Import Session from auth.json**. Posting is unchanged after import. See `docs/platforms/ONLYFANS_SESSION_IMPORT.md`.
- **Windows WebView test VM:** `tools/windows-vm/` provides a reusable libvirt/KVM harness for provisioning and managing a Windows 11 functional-test VM. `make test-functional-win-vm` runs the functional suite inside the guest over SSH from a Linux shell and exits with the guest's own pytest status; `make test-functional-win-vm-clean` reverts to the baseline snapshot first. Pass `PYTEST_ARGS="..."` to run a subset. Credentials are read from the host share and never written to the guest disk.
- **Linux packaging:** Release builds now include DEB, RPM, AppImage, and Snap packages for amd64 and arm64.

### Changed
- **Snapchat support paused (v1.8.43):** Snapchat was removed from setup, Settings, and the post composer after an authenticated review found its web app had no upload control and required interactive camera capture. Platform code and existing sessions remained in place at that time; support was later removed entirely (see Removed above).
- **Accent color moved from teal to a muted blue, composer text is larger:** `tokens.ACCENT` is now `#5B84C4` instead of `#45D6C4` — used for focus borders, the toggle switches' "on" track, links, and text-selection highlight. The post composer's text box also now renders at 15pt instead of the app-wide 10pt body size (this includes emoji, since they're just glyphs in the same text stream).
- **"Ready"/Test Connections/Post Now moved from vibrant green to a cornflower blue:** `tokens.SUCCESS` is now `#5C7CFA` instead of `#34D399` — a distinct, brighter blue from the new muted `ACCENT`, used consistently rather than an accent/success color pair.
- **CI coverage gating:** Codecov now enforces explicit 80% project and patch
  targets, and the required lint/test job runs independently of release-info
  resolution so a skipped dependency cannot satisfy the branch-protection gate.
- **Documented that GaleFling never offers mixed image+video posts:** the composer treats a video as a sole attachment for every platform — **Add Media** is disabled once a video is attached, and a video selected alongside images is skipped. That is a product restriction, not a platform limitation: Instagram, Threads and Fansly all accept mixed posts, and the Instagram and Threads adapters publish one today via `post(media_paths=[image, video])`, which the functional suite covers by calling the adapter directly since the GUI cannot produce such a selection. `max_media_attachments` counts images only and is no longer commented as though "video is always 1" were a platform property. Recorded in `docs/platforms/PLATFORM_SPECS.md` with the per-layer breakdown.

- **OnlyFans login removed in favor of session import:** GaleFling no longer offers a login window for OnlyFans in Settings, the setup wizard, or the connection-test dialog. OnlyFans' login form rejects embedded browsers regardless of whether the credentials are correct, and a failed attempt invalidates the session — so offering the path actively cost users their working session. Sessions are imported instead. Other WebView platforms are unaffected.
- **Release notes generation:** GitHub release notes are now generated by GitHub's native `generate_release_notes` (via `softprops/action-gh-release`) instead of being parsed out of `CHANGELOG.md`. This lists the merged PRs since the previous release directly from git/PR history, so notes are accurate for every release — including dependency-bump and chore releases that don't touch `CHANGELOG.md` — without depending on the changelog being kept in sync with each tag. `CHANGELOG.md` itself is unaffected and continues to be maintained per the release checklist; it's just no longer the release-notes data source. Removed `scripts/release_notes.py` and its test, which implemented the old changelog-parsing approach.

- **Dropped the "(API)" suffix from Instagram's and Threads' display names:** `META_INSTAGRAM_API_SPECS.platform_name` and `META_THREADS_API_SPECS.platform_name` are now plain `Instagram` and `Threads` everywhere they're shown — the composer's character counter, text-length error messages, image preview tab titles, and the Meta settings pages — matching Facebook Page, which never carried an API-vs-something-else marker. Instagram's suffix existed only to distinguish it from a since-unused legacy `INSTAGRAM_SPECS` (never registered in `PLATFORM_SPECS_MAP`, unreferenced anywhere else), which is now removed.
- **Meta settings split into Facebook Page, Instagram, and Threads pages:** the combined "Meta" sidebar entry — which stacked all three platforms' connected-account and app-credential sections onto one scrolling page — is now three separate sidebar pages, one per platform, matching how Twitter and Bluesky already get their own page. Each page shows only that platform's connected accounts and App ID/Secret fields. The OAuth Redirect URI is genuinely shared infrastructure (Meta requires the same relay URL registered on all three app dashboards), so it still appears as one field per page, but the three fields are kept in sync live — editing it on any one updates the other two immediately, and Save persists a single value. Log lines for connect/disconnect/test/clear actions now read `Settings > Threads > ...` (etc.) instead of `Settings > Meta > ...`. See `docs/platforms/META_APPS.md`, `docs/platforms/THREADS.md`, `docs/platforms/INSTAGRAM.md`, and `docs/platforms/FACEBOOK.md`.
- **OnlyFans and Fansly support disabled:** neither appears in the setup wizard, Settings, or the post composer. This is a risk decision, not a technical failure — both platforms work — paused at Rin's request because both are aggressive about detecting and banning automation, and both support post scheduling, a stronger automation signal than a one-off manual post. Support is paused rather than removed: the platform code, specs, and existing sessions are untouched, but their functional tests are now skipped rather than run, since continuing to exercise the automation carries the same risk. A 2026-08 investigation into automating OnlyFans login (to remove the manual `auth.json` export step) found the embedded Qt WebEngine browser cannot get past Cloudflare Turnstile on Linux — bare metal or VM — while the identical automation succeeds cleanly on Windows and a real, human-driven Chrome browser succeeds on the same Linux machine; an extensive fingerprint sweep found no single spoofable cause. See `docs/platforms/ONLYFANS.md` and `docs/platforms/FANSLY.md`.

### Fixed
- **The emoji picker popup opened off the right edge of the window:** `EmojiPickerButton._show_popup()` anchored the popup's top-left corner to the button's bottom-left, so the ~360px-wide popup extended rightward from wherever the button sat — clipping against the window or screen edge when the button (as in the post composer) sits near the right side. It now anchors its top-right corner to the button's bottom-right instead, opening leftward into open space.
- **Video thumbnail generation leaked real image/video files into `/tmp` on every use, including in production:** `extract_thumbnail()` creates its output via `tempfile.NamedTemporaryFile(delete=False)`, and nothing ever deleted the returned path — `image_preview_tabs.py` calls it for real every time a user previews a video attachment (not just in tests), and neither of its two call sites, nor the file's own exception path, cleaned it up. Both `VideoPreviewTab` call sites now delete the thumbnail immediately after loading it into a `QPixmap` (the file's content is already fully in memory by then), and `extract_thumbnail()` itself now cleans up on an exception raised after the temp file is created, not just on a plain non-zero return code. Also removed `image_processor.generate_thumbnail()` — the image-side counterpart, dead code with no callers outside its own test, which was the other source of leaked files. `tests/conftest.py` gained a session-wide `tempfile.tempdir` redirect so any *other* ad-hoc `tempfile.NamedTemporaryFile()` call during a test run lands in pytest's own auto-rotated temp area instead of the shared OS temp dir, rather than requiring every test to remember explicit cleanup.
- **The emoji-picker icon (and the media-chip remove icon) were invisible:** `icons/ui/*.svg` are plain black-fill Material Symbols with no theme awareness, so used directly they rendered as black-on-near-black. New `src/gui/icon_utils.py` (`tinted_pixmap`/`tinted_icon`) rasterizes an SVG and recolors it via `QPainter.CompositionMode_SourceIn`, generalizing a technique that already existed just for the setup wizard's checkmark icon. `emoji_picker.py` and `post_composer.py`'s icon loaders now tint to `TEXT_SECONDARY`; `setup_wizard.py`'s checkmark loader was refactored onto the shared helper instead of keeping its own copy.
- **Nearly all body text in the dark UI was silently rendering in the wrong color:** `tokens.FONT_BODY`'s weight (`40`) and `FONT_BODY_STRONG`'s (`55`) are not valid Qt6 QSS `font-weight` values — Qt accepts only `normal`/`bold`/`100`-`900` in steps of 100 (https://doc.qt.io/qt-6/stylesheet-reference.html#font-weight), and silently drops the *entire* declaration block containing an invalid one rather than just that property. Both values fed the global `QWidget { color: ...; font-weight: ...; }` and `QPushButton { ...; font-weight: ...; }` rules in `theme.py`, so `color: {tokens.TEXT}` never actually applied to almost anything: post text, character counts, platform names, media buttons, and more all fell back to a dim, low-contrast gray instead of the intended white. Confirmed by isolated test — `font-weight: 40` drops `color: white` entirely; `font-weight: 400` (the equivalent valid value) doesn't. Weights are now `700`/`600`/`400`/`400` for `FONT_HEADING`/`FONT_BODY_STRONG`/`FONT_BODY`/`FONT_MONO`. `tests/test_theme.py` gained regression tests asserting every `font-weight` in `GLOBAL_QSS` and every `FONT_*` token is a value Qt's QSS parser actually accepts.
- **Threads and Instagram carried a redundant "(API)" suffix:** `platform_name` is now plain `Instagram`/`Threads`, matching Facebook Page which never had one. Also removed a dead, unregistered legacy `INSTAGRAM_SPECS` that duplicated the unadorned name.
- **Platform toggle switches had no visible knob:** the `QCheckBox::indicator` was a single solid-colored pill with no thumb, indistinguishable from a plain colored button. `platform_selector.py` now paints a real track-and-knob switch (`_ToggleSwitch`), and the "Ready" status pill gained a tinted background fill instead of a bare 1px outline — both were easy to miss against the dark theme.
- **Test Connections / Post Now used an off-palette green:** replaced the hardcoded Material `#4CAF50` with the theme's own `SUCCESS` token and dark (`CANVAS`) text for stronger contrast, plus proper hover/pressed states via a new `tokens.darken()` helper. Caught and fixed a stray literal `}}` in the button stylesheet along the way, which had been silently breaking that QSS parse too.
- **A FetLife functional test silently deleted the artifact it had just proven existed:** `test_text_post_creates_a_post` (formerly `test_text_post_submit_and_delete`) posted a real status, asserted it was on the feed, then unconditionally deleted it via `_delete_status_by_tag()` — the only mutating WebView test in the suite that did this. Every other mutating WebView test (Fansly's, and FetLife's own picture/video tests) leaves what it creates up unconditionally by design, so a later inspection or re-verification always has evidence to check; this one left nothing, and its tag was unfindable minutes after a passing run. `_delete_status_by_tag()` is retained, working and documented, for task #420's planned opt-in deletion pass rather than being removed, since it is genuine hard-won UI-automation work (a trusted mouse click through FetLife's icon-only overflow menu, since the Delete handler is bound in JavaScript and ignores a synthetic click) with nowhere else to live yet.
- **Exception messages could carry access tokens and app secrets into submitted logs:** six `except Exception as exc:` handlers across the Threads, Instagram and Facebook Page adapters logged `{exc}` directly. A `requests` error renders the request URL, and every one of those calls puts `access_token` in the query string — so a connection failure during a connection test, permalink fetch, or quota check wrote a live token into `app_*.log`, which is exactly the file users submit for support. All six now pass through the existing `redact_credentials()` helper, which masks the value while keeping the URL and error type, so the log stays debuggable. `redact_credentials()` itself gained `client_secret=` / `app_secret=` patterns — the Meta OAuth exchanges send those, and the Facebook leg sends them as GET query params, so an error there rendered the **app secret** rather than a user token. The helper had no test coverage at all despite being security-relevant; it now has cases for every shape a secret reaches a log in.
- **Facebook Page video posts returned no link:** `_post_video()` hardcoded `post_url=None` and `url_captured=False`, so a video published to a Page produced a result the **Results** dialog could not link to — unlike text and photo posts. The cause is that a video upload answers with a bare object ID rather than a `{page_id}_{post_id}` feed post ID, and `_build_post_url()` requires the underscore. The permalink lives on the video node instead and arrives site-relative (`/reel/<id>/`), so it is now fetched and made absolute. The lookup is best-effort: a video that published successfully is never downgraded because the follow-up request failed, and a failure is logged by exception class name only, since a `requests` error renders the request URL and that URL carries `access_token` into logs users submit for support.
- **Threads text posts failed intermittently:** `_post_text()` published its media container the instant it was created, while every other Threads post path (`_post_image`, `_post_video`, `_post_carousel`) polls the container until it reports `FINISHED` first. A text container carries no media to fetch or transcode, so it looks like it should be publishable immediately — but it is not. Publishing too early fails with `code 24` / *"The requested resource does not exist"*, which reads like a bad container ID rather than a timing problem, and whether it happened at all depended on how fast the container settled. Measured live: `IN_PROGRESS` on the first poll, `FINISHED` roughly 3 s later. Text posts now wait like the others. The unit test's mock gained a `status` field to match; without one, the new poll runs to the full timeout rather than failing, so a stale mock hangs the suite instead of reporting.
- **Fansly media posts published nothing:** with media attached, clicking **Post** did nothing at all, while caption-only posts worked. Fansly's submit is a `<div class="btn new-post-btn solid-blue disabled">` — `disabled` is a *class*, not the DOM property, and nothing about a `<div>` stops a synthetic click being delivered. Clicking it while disabled therefore succeeded, reported success, and published nothing. Measured against the live composer, the control stays disabled for **~5 seconds** after the attachment appears in the composer while Fansly finishes processing the upload, and the click was happening at 2. The functional suite now waits for the `disabled` class to clear before clicking and treats a still-disabled control as a refusal to click rather than a click that silently did nothing. `media-upload-container` gaining a child is not the same as being ready to post.
- **Fansly's greeting prompt swallowed the first click on the page:** the **Enable Push Notifications** dialog puts a 1270 × 900 backdrop over the entire composer, so the first click anywhere — the user's included — is spent dismissing it rather than doing what was intended. It is now dismissed by shipped code after load instead of being absorbed by whatever happened to be clicked first.
- **A Fansly media assertion could pass on a post with no media:** the functional check walked up from the caption until it found any image, and the *first* one it met was the 56 × 56 author avatar in `div.feed-item-meta-wrapper` — present whether or not the upload landed. It also kept climbing into `div.feed-content`, which holds other posts' media (20 images at the level just above the post). The check is now scoped to the enclosing `.feed-item`, excludes the post header, and reports the matched image's dimensions and classes so a pass can be audited rather than trusted.
- **Fansly's connection test could never succeed:** `_is_login_redirect_url()` prefix-matched the platform's `LOGIN_URL`, and Fansly's is the bare origin `https://fansly.com/` — which is a prefix of every page on the site. Every Fansly URL was therefore classified as a login redirect, so **Settings → Test Connection reported "session expired" against a perfectly valid session**. Prefix matching now applies only when `LOGIN_URL` has a path of its own (FetLife's `/login`); for a bare origin, only the landing page itself counts. No other platform was affected — OnlyFans and Snapchat set no `LOGIN_URL`.
- **Fansly's declared text limit was wrong:** `max_text_length` was 3000, but the composer's textarea declares `maxlength=2048`. GaleFling injects text programmatically, which bypasses `maxlength`, so a body between 2049 and 3000 characters would have been placed in the composer already over the platform's own limit. Now 2048.
- **FetLife text posts never actually posted:** GaleFling pointed its text composer at `fetlife.com/posts/new`, which is FetLife's **writing** composer. That form requires a `post[title]` field GaleFling has no input for, so every submit failed validation and bounced back to the feed without creating anything. Text posts now use FetLife's **status** composer on the feed (`textarea[name="body"]`, submit button "Say It!"), which needs no title. `max_text_length` changed from unlimited to **690 characters**, the cap FetLife shows in its own composer (it sets no `maxlength`; the submit button simply disables past it). Media posts are unaffected; they were always routed to the separate picture and video composers.
- **FetLife post URLs were never captured:** `SUCCESS_URL_PATTERN` expected `users/<id>/statuses/<id>`, but every real FetLife permalink is username-scoped — `fetlife.com/<username>/s/<id>` for a status, `/<username>/pictures/<id>` and `/<username>/videos/<id>` for media. No post of any kind could ever match, so URL capture silently never fired. Confirmed against a live status and a live picture upload; all forms are now accepted.
- **The FetLife mutating functional test could not fail:** it asserted only that the URL was no longer the composer. A rejected submit bounces to the feed and satisfied that, so the test reported success while creating nothing at all — and the platform docs recorded that bounce as "the post was still submitted". The test now proves the status is present on the feed before passing, and reports honestly when cleanup leaves one behind.
- **One failing WebView functional test wedged every test after it:** `BaseWebViewPlatform._evict_profile()` only drops the shared-profile registry key — it does not destroy the `QWebEngineProfile` or release Chromium's lock on `webprofiles/<account_id>/`. When a test failed, pytest kept the assertion traceback alive, and with it the test frame's `view` / `page` / `platform` locals, so the profile survived the test. The next test then opened a second profile against the same persistent storage path, after which every page load returned an empty URL and the process hung at exit. Teardown now clears `platform._profile` as well as `_view` / `_page`, destroys the pages before evicting, and runs a collection pass; functional tests also carry a hard `pytest-timeout` ceiling so a wedged profile fails one test with stack dumps instead of stalling the run.
- **FetLife picture attach was verified against the wrong element:** `pictures/new` renders two file inputs — a hidden picker carrying the `accept` list, and the real `picture[attachments][]` field — and FetLife moves the file between them asynchronously while clearing the picker. A comma-list `querySelector` returned the picker, so a *successful* attach read back as zero files. Attach success is now observed by polling total files across every file input on the form. `videos/new` has a single input and never showed this.
- **FetLife upload-consent helper could tick unrelated checkboxes:** the previous test helper matched checkbox labels against a keyword allowlist that included `age` — a substring of `image`, `manage`, `page` and `message` — guarded only by a blocklist that happened to contain `avatar`. On a form that also carries `picture[is_avatar]` (which replaces the account avatar), that is one FetLife wording change away from an unwanted side effect. Consent is now matched by exact field name (`picture[is_certified]` / `video[is_certified]`), reports the checkbox's real state rather than the attempt, and the functional test asserts the avatar box stays unchecked.
- **Post-deletion cleanup could click an unrelated form:** the functional-test delete confirmation selected the first `button[type="submit"]` anywhere on the page, which on FetLife is the site search form, and reported success whether or not anything was clicked. The confirmation is now scoped to the dialog the delete action opened and matched by label, and the reported outcome reflects whether a control was actually clicked.
- **Renderer-crash detection was suppressed too broadly:** functional tests ignored every clean renderer exit, including one that happened mid-test. Clean exits are now ignored only while a test WebView is deliberately being torn down.
- **Facebook OAuth requested a scope that broke the whole authorize request:** `pages_manage_engagement` was requested on the grounds that it was "required for photo posts." It is not — it covers creating, editing and deleting comments and likes, which GaleFling never does, and photo/video publishing is covered by `pages_manage_posts`. Meta expands it to its documented `pages_read_user_content` dependency, which the app does not hold, so the authorization dialog rejected the entire request with `Invalid Scopes: pages_read_user_content` — naming a scope GaleFling never sent. The scope is no longer requested. See `docs/platforms/FACEBOOK.md`.
- **Threads OAuth used Instagram's endpoints:** The Threads connect flow sent the Threads App ID to `api.instagram.com/oauth/authorize` and exchanged the code at `api.instagram.com/oauth/access_token`. Instagram's OAuth service rejects a Threads app ID outright, so every Threads connection attempt failed with "Invalid Request: Request parameters are invalid: Invalid platform app". Threads now authorizes at `threads.net/oauth/authorize` and exchanges at `graph.threads.net/oauth/access_token`, per the Threads API. Instagram and Facebook Page flows are unchanged.
- **Snapchat navigation loop:** `SnapchatPlatform` rewrote `www.snapchat.com/web` navigations from within its own `urlChanged` handler, so each rewrite triggered another and the two branches alternated indefinitely — 12 navigations for a single page load. Snapchat answered the resulting request storm with HTTP 429, served from the web-app URL itself, so the app never rendered. Each destination is now navigated to at most once.
- **"Session expired" shown immediately after a successful OnlyFans import:** GaleFling's session check reads Chromium's on-disk cookie database, which is only written every 20–35 seconds, so a valid freshly imported session read as expired until the next flush. A session imported within the last minute is now trusted — the import already confirmed Chromium's live cookie store accepted it.
- **WebView sessions were never persisted:** Every WebView platform silently ran in a throwaway off-the-record profile. `QWebEngineView.setPage()` does not transfer ownership to Python, so the page was garbage-collected as soon as the view was created and the view fell back to Qt's default profile, which never writes a cookie database. This affected all WebView platforms, not just OnlyFans, and is a likely cause of long-standing "session not persisting" reports.
- **OnlyFans media limits:** Corrected against the constraints OnlyFans publishes in `GET /api2/v2/init`. Photo attachments per post 4 → 40, max image dimensions 4096×4096 → 10000×10000, WEBP removed (OnlyFans rejects it for post media), GIF added, and the accepted video containers extended from MP4/MOV to all eight OnlyFans accepts. HEIC remains excluded because the image pipeline cannot decode it.
- **Fansly and FetLife WebView composers:** Detect Fansly's non-redirecting logged-out landing page and current custom login controls, open its authenticated `/home` composer, pre-fill FetLife's current Lexxy editor through its form-control API, recognize the current picture/video upload inputs, dismiss recurring FetLife **Maybe Later** prompts, and close functional-test WebViews cleanly before reusing their persistent profiles.

## [1.8.15] - 2026-05-07

### Fixed
- Release automation now builds and publishes from the same workflow run that creates the `APP_VERSION` tag, avoiding reliance on GitHub Actions triggering a second workflow from a `GITHUB_TOKEN` tag push.
- Removed the redundant standalone CI workflow; the release workflow now owns both PR/branch CI and beta release builds.

## [1.8.14] - 2026-05-07

### Changed
- Release automation now derives tags from `APP_VERSION`, automatically creates patch-version commits for `master` pushes when the checked-in version is stale, and validates pushed tags against the code version before building.
- Updated release documentation so agent and contributor instructions match the `APP_VERSION`-driven release flow.

## [1.8.11] - 2026-04-09

### Fixed
- **Settings — Export Test Config:** Corrected exported variable names for Meta AWS credentials (`META_AWS_*` instead of `AWS_MEDIA_STAGING_*`) to match what functional tests read. Added missing Instagram, Meta Threads, and Facebook Page OAuth token exports (`INSTAGRAM_ACCESS_TOKEN`, `INSTAGRAM_BUSINESS_ACCOUNT_ID`, `META_THREADS_ACCESS_TOKEN`, `META_THREADS_USER_ID`, `META_FACEBOOK_PAGE_ACCESS_TOKEN`, `META_FACEBOOK_PAGE_ID`). Removed app credentials, OAuth relay URI, and Twitter OAuth 2.0 fields that functional tests do not consume.
- **Dev container:** Restored accidentally overwritten `python.defaultInterpreterPath` setting in `devcontainer.json`.

## [1.8.10] - 2026-04-09

### Changed
- **Functional tests — Facebook Page:** Added `test_multi_photo_post` (2-photo feed post via the unpublished-photos + `/feed` workflow) and `test_video_post` (direct binary video upload) to `test_meta_facebook_page_post.py`. All four post types supported by the platform now have functional test coverage.

## [1.8.9] - 2026-04-09

### Changed
- **Functional tests — `.env.example`:** Replaced platform-specific `INSTAGRAM_AWS_*` vars with a single shared `META_AWS_*` block used by both Instagram and Threads. Added the missing `META_THREADS_ACCESS_TOKEN` / `META_THREADS_USER_ID` API credential block. Added `META_FACEBOOK_PAGE_ACCESS_TOKEN` / `META_FACEBOOK_PAGE_ID`. All credential sections now match the full set of active API platforms.
- **Functional tests — Threads:** Added image, video, and 2-image carousel post tests to `test_meta_threads_post.py` using the shared `meta_aws_credentials` fixture (skip automatically when AWS not configured). Added `_delete_post` cleanup helper.
- **Functional tests — Instagram:** Updated `test_instagram_post.py` to use `meta_aws_credentials` fixture (renamed from `instagram_aws_credentials`).
- **Functional tests — conftest:** Renamed `instagram_aws_credentials` fixture to `meta_aws_credentials`; reads `META_AWS_*` env vars.

## [1.8.8] - 2026-04-09

### Changed
- **Functional tests — Instagram:** Rewrote `test_instagram_post.py` to test against `graph.instagram.com` (the Instagram Graph API path used by `MetaInstagramPlatform`) instead of the legacy `graph.facebook.com` / Facebook Page photo-upload workflow. Added tests for connection, bad-token handling, text-only rejection, caption length validation, single image post, PNG image post, video post, and 2-image carousel post. Media posting tests skip automatically when AWS staging credentials are not configured.
- **Functional tests — conftest:** Added `instagram_aws_credentials` fixture for S3 media staging tests. Removed unused `INSTAGRAM_PAGE_ID` from the `instagram_credentials` fixture. Updated `.env.example` to document the new AWS staging variables.

## [1.8.7] - 2026-04-09

### Changed
- **Platform logging improvements:** All API platforms (Instagram, Threads, Facebook Page, Twitter, Bluesky) now log debug-level entries for media uploads, S3 staging start/complete, media container creation, and container status poll cycles. Pre-post validation failures are now logged at WARNING level with the specific reason. Threads quota usage is now logged at DEBUG level.
- **Credential redaction:** `redact_credentials()` helper added to the logger module; applied to all Meta API error response bodies (including the raw-text fallback in `_log_api_error`) and to exception messages and tracebacks logged via `log_error()`. Patterns covered: `access_token`, `access_token_secret`, `page_access_token`, `app_password`, `api_key`, `api_secret`, and Bearer tokens.

## [1.8.6] - 2026-04-09

### Added
- **Settings > Reset Configuration:** New menu item that wipes all stored credentials, resets all settings to defaults, and destroys all WebView session storage (Snapchat, OnlyFans, Fansly, FetLife). Requires confirmation before proceeding.

### Fixed
- **Dev container:** Added `shellcheck` to the `onCreateCommand` apt install list so `make lint` passes in fresh dev container environments.

## [1.8.5] - 2026-04-09

### Added
- **Setup wizard credential import page:** A new "App Credentials" page is now the second page of the setup wizard (after Welcome), allowing users to import the credentials JSON file before reaching the platform-specific pages. This ensures Meta app credentials, Twitter OAuth, and AWS staging credentials are available when the user gets to those pages.

### Changed
- **Meta API error logging:** All three Meta platform adapters (`MetaThreadsPlatform`, `MetaInstagramPlatform`, `MetaFacebookPagePlatform`) now log the full Meta API error body (error code, subcode, type, message) on any failed HTTP response. This makes misconfigured app settings (wrong app ID, missing scopes, app not in dev mode, wrong redirect URI) diagnosable from the app log rather than appearing as a generic post failure.
- **`meta_facebook_page.py`:** Added `_PostError` exception class (was missing) so that unexpected API errors in `_raise_for_status` are caught cleanly by `post()`.

## [1.8.4] - 2026-04-09

### Changed
- **Instagram platform refactored to `MetaInstagramPlatform`:** Renamed `instagram.py` → `meta_instagram.py`, class `InstagramPlatform` → `MetaInstagramPlatform`, platform ID `instagram` → `meta_instagram`, account IDs `instagram_1/2` → `meta_instagram_1/2`. Now uses the Instagram Login API path (`graph.instagram.com`) with S3 media staging and container status polling, consistent with the META_REFACTORING specification and the naming conventions of `MetaThreadsPlatform` and `MetaFacebookPagePlatform`.
- **Settings dialog:** Removed legacy manual Instagram credentials tab; Instagram accounts are now connected via the Meta tab OAuth flow.
- **`meta_connect_dialog`:** OAuth credential saves now include `user_id` alongside `external_account_id` for consistent credential loading across Threads and Instagram platform adapters.

## [1.8.3] - 2026-04-09

### Added
- **Meta setup wizard page:** `MetaApiSetupPage` added to the setup wizard for connecting Threads and Facebook Page accounts during initial setup, with per-account Connect buttons and live status indicators.
- **Meta settings test connection:** Settings → Meta tab now shows a "Test Connection" button for each connected Meta account, with a success/failure dialog.
- **Devcontainer auto-setup:** `.devcontainer/devcontainer.json` now installs all required Qt system libraries and creates the Python virtualenv with all dependencies on container creation.

### Changed
- **Unit tests no longer require GPU:** All WebView platform imports in `settings_dialog.py` are now lazy, breaking the WebEngine import chain that caused test crashes in headless environments. `QTWEBENGINE_CHROMIUM_FLAGS` is set automatically in `conftest.py` for CI and container runs. Functional test WebEngine init is skipped when only unit tests are collected.
- **Makefile:** `make test` and `make test-cov` now set `QT_QPA_PLATFORM=offscreen` before launching pytest.

## [1.8.2] - 2026-04-05

### Added
- **OAuth relay for Meta connect flows:** Meta's app dashboard validator rejects `http://localhost` redirect URIs. Added a `GET /oauth/callback` route to the existing `galefling-log-upload` Lambda / API Gateway stack at `galefling.jasmer.tools`. The relay accepts the Meta callback, decodes the active port from the OAuth `state` parameter, and issues a 302 to `http://localhost:{port}/oauth/callback`. Meta sees HTTPS; GaleFling's local server receives the code unchanged.
- **`make_state` / `parse_state` helpers** in `src/core/meta_oauth.py`: encode the active port and a CSRF token into the OAuth `state` parameter as base64url JSON so the relay can decode the port without touching the redirect URI.
- **`oauth_redirect_uri` setting:** `AuthManager` now stores and retrieves the Meta OAuth relay URL (`https://galefling.jasmer.tools/oauth/callback` by default). Importable via the `meta.oauth_redirect_uri` field in the credential JSON file. Editable in Settings → Meta → OAuth Relay. Exported to the functional test `.env` as `META_OAUTH_REDIRECT_URI`.
- **Infrastructure:** `infrastructure/galefling-log-upload.yaml` gains the `OAuthCallbackRoute` resource, `GET` added to `CorsConfiguration.AllowMethods`, and an `OAuthRelayCallbackUrl` output. `infrastructure/lambda_function.py` gains the `_handle_oauth_callback` function and a `rawPath` dispatch check at the top of `lambda_handler`.

### Changed
- **`MetaOAuthWorker`** now uses `make_state(port)` instead of a plain random token for the OAuth state, and passes the configured relay URL as `redirect_uri` (to both the authorization request and the token exchange call) instead of a dynamic `http://localhost:{port}` URI.

## [1.8.1] - 2026-04-02

### Added
- **Meta OAuth connect flows (Phase 3):** Settings → Meta tab now has functional "Connect Account" buttons for Threads, Instagram, and Facebook Page. Each flow opens the system browser, captures the OAuth callback via a temporary localhost HTTP server, exchanges for a long-lived token, and stores credentials. Facebook Page connections include a page selector when the user manages multiple pages. Disconnect buttons remove the account and its stored token.
- **`MetaOAuthFlow`:** New `src/core/meta_oauth.py` module handling auth URL construction, short-lived → long-lived token exchange, user info fetch, and Facebook Page listing/token exchange for all three Meta providers.
- **`MetaOAuthWorker` / `MetaConnectDialog`:** New `src/gui/meta_connect_dialog.py` providing background-thread OAuth execution with a progress dialog UI.
- **Platform specs:** `META_THREADS_API_SPECS`, `META_INSTAGRAM_API_SPECS`, and `META_FACEBOOK_PAGE_SPECS` added to `PLATFORM_SPECS_MAP` in `constants.py`.

## [1.8.0] - 2026-04-02

### Added
- **Infrastructure:** `infrastructure/galefling-media-staging.yaml` CloudFormation stack for the S3 media staging bucket used by Instagram and Threads publishing. Configures public-read bucket policy, 7-day object expiry lifecycle rule, 1-day incomplete multipart upload abort rule, SSE-S3 encryption, and a dedicated IAM user (`galefling-media-staging`) with `s3:PutObject`-only access.
- **Credential import:** New "Import Credentials from JSON…" button in Settings → Advanced. Imports app-level credentials for Meta Threads, Meta Instagram, Meta Facebook, Twitter OAuth 2.0, and AWS media staging from a single JSON file. Partial imports (missing platforms) are valid. Credentials are stored locally; the source file is not modified.
- **AWS settings:** New AWS Media Staging group in Settings → Advanced showing the configured Access Key ID (partially masked), Region (read-only, `us-west-2`), S3 Bucket Name field, and a "Test S3 Connection" button that performs a `PutObject` probe to verify credentials and bucket access.
- **Meta tab in Settings:** New Meta tab showing per-platform connection status for Threads, Instagram, and Facebook Page. OAuth connect flows are not yet implemented (Phase 3).
- **`AuthManager`:** New credential storage methods for Meta app credentials (Threads, Instagram, Facebook), Twitter OAuth 2.0 app credentials (stored separately from existing OAuth 1.0a credentials to preserve backward compatibility), and AWS media staging credentials.
- `boto3` added to `requirements.txt` for S3 operations.

## [1.7.20] - 2026-03-26

### Changed
- Functional test documentation updated: `make test-functional-cmd` is now clearly marked as the required command in WSL (running tests directly via `python -m pytest` in WSL skips all WebView tests).
- `make help` now labels each target with its required environment: `[Linux/WSL]`, `[WSL→Win]`, or `[Windows]`.

## [1.7.19] - 2026-03-26

### Fixed
- Threads platform was not appearing as enabled in the main window after login: `ThreadsPlatform` was missing from `_PLATFORM_FACTORIES` in `main_window.py`, so Threads accounts were silently skipped when building the platform list.
- Threads login button in Settings showed "platform not supported" modal: `ThreadsPlatform` was missing from `_create_webview_platform()` in `settings_dialog.py` (import, cookie domain map, and factory case all added).
- Threads URLs updated from `threads.net` to `threads.com` following Meta's domain migration (`COMPOSER_URL`, `LOGIN_URL`, `SUCCESS_URL_PATTERN`, `COOKIE_DOMAINS`); `threads.net` retained in `COOKIE_DOMAINS` for backwards compatibility.

## [1.7.18] - 2026-03-25

### Added
- `make test-functional-cmd` and `make venv-win` targets to run functional tests as a native Windows process from WSL via PowerShell, giving full GPU/display access for WebView tests.

### Changed
- `requirements-dev.txt` now includes `requirements.txt` via `-r`, so a single `pip install -r requirements-dev.txt` installs all dependencies.
- Functional test conftest now sets `--no-sandbox` for QtWebEngineProcess when running from a UNC network path (e.g. WSL filesystem via `\\wsl.localhost\...`), fixing WebView test failures when invoked via `make test-functional-cmd`.

## [1.7.17] - 2026-03-20

### Changed
- Makefile `clean` target now uses `|| true` so permission errors on `.pytest_cache/` don't fail the build.
- Release checklist and Windows dev commands updated to use `make lint` / `make test-cov` (shellcheck now available via PATH in Git Bash).

## [1.7.16] - 2026-03-20

### Fixed
- Code style: reformatted `main_window.py` to satisfy ruff format checks (CI lint gate).

## [1.7.15] - 2026-03-20

### Fixed
- mypy `union-attr` errors in `onlyfans.py` and `fetlife.py` for nullable `QWebEngineScriptCollection` returns; `assignment` error in `main_window.py` for `_pending_login_platform`.

### Changed
- CLAUDE.md now documents the Windows mypy command and requires it as part of the release checklist.

## [1.7.14] - 2026-03-20

### Fixed
- Code style: reformatted 5 files to satisfy ruff format checks (CI lint gate)

## [1.7.13] - 2026-03-20

### Fixed
- Test suite: fixed 5 pre-existing failures — patched WER report collection in log uploader test, normalized path separators in webview and log directory tests, fixed Windows-incompatible raw backslashes in draft JSON fixture, and relaxed locked-DB timing threshold

## [1.7.12] - 2026-03-20

### Added
- Remote debugging support: enable Chrome DevTools Protocol (CDP) access to WebView via Settings → Advanced, with configurable port (default 9222) and port-conflict warning on startup
- Per-account process-lifetime WebView profile registry: all windows for the same account share a single Chromium browser context, preventing Cloudflare from re-challenging after login
- DOM-based session expiry detection (`SESSION_EXPIRED_SELECTORS`) for platforms that render login forms inline without a URL redirect (OnlyFans)
- `SESSION_EXPIRED_CHECK_DELAY_MS` class attribute to wait for JS-framework-rendered login forms before running the DOM check
- `CONNECTION_TEST_STARTUP_DELAY_MS` class attribute to defer the first navigation until Chromium's cookie store has loaded from disk
- FetLife: injected script fixes Vue-controlled "remember me" checkbox interaction in the embedded WebView
- OnlyFans: injected script fixes Vue-controlled 2FA "remember me" checkbox; intercepts auth/2FA network requests for diagnostic logging
- New per-platform setup docs in `docs/platforms/` for Bluesky, Fansly, FetLife, OnlyFans, Snapchat, Threads
- `docs/testing/CHROME_DEBUGGING.md`: guide for using Chrome DevTools to inspect WebView sessions
- `docs/plans/SNAPCHAT.md`, `docs/plans/INSTRUMENTATION.md`: planning documents for upcoming work
- Connection test progress dialog: live per-account spinner rows with ✔/✘ results; failed WebView accounts show an inline "Open Login Window" button

### Changed
- Snapchat: replaced WebGL disabling with URL interception to prevent renderer crash (exit code −1073741819) on `www.snapchat.com/web`; session expiry now detected by subdomain (`www.snapchat.com` vs `web.snapchat.com`) rather than URL path patterns
- Snapchat: post-login redirect to `www.snapchat.com/web` is intercepted and replaced with a direct navigation to `web.snapchat.com`
- OnlyFans: added 8 s DOM check delay and 25 s connection test timeout to accommodate Cloudflare JS challenge; startup navigation delayed 2 s to allow cookie store initialisation; removed `sess` from auth cookie list
- Connection test flow refactored: API platforms now run in a background `QThread` (groups in parallel, accounts within a group serialised); WebView platforms continue to run on the main thread; results shown in a live progress dialog instead of a summary message box
- Settings dialog keeps the most recently used login platform alive briefly after the login window closes, preventing Chromium from interrupting background cookie writes
- Reset Session Cookies now evicts the in-memory profile registry entry so the next login window starts with a fresh Chromium context
- `default_config.json`: removed `version` key (version is derived solely from `src/utils/constants.py`)
- Docs reorganised: platform guides moved to `docs/platforms/`, test guides to `docs/testing/`

## [1.7.4] - 2026-03-17

### Added
- OnlyFans composer click expansion: test attempts to click the compose area to expand the contenteditable editor before text injection
- Snapchat text injection test for environments with WebGL support (native Windows)
- Windows setup instructions in `docs/FUNCTIONAL_TESTING.md` with prerequisites, commands, and display mode comparison
- `make test-functional-xvfb` target for running tests under Xvfb virtual display

### Changed
- Functional test conftest no longer forces offscreen mode when a real display (WSLg, X11, Wayland) is available — enables GPU-dependent tests on capable systems
- Renamed docs to uppercase with underscores: `architecture-overview.md` → `ARCHITECTURE_OVERVIEW.md`, `build-and-release.md` → `BUILD_AND_RELEASE.md`, `media-processing.md` → `MEDIA_PROCESSING.md`, `platform-specs.md` → `PLATFORM_SPECS.md`, `threads-integration.md` → `THREADS.md`, `RELEASE-TESTING.md` → `RELEASE_TESTING.md`, `FUNCTIONAL_TESTS.md` → `FUNCTIONAL_TESTING.md`
- Updated all cross-references in AGENTS.md and CHANGELOG.md to match renamed docs

## [1.7.3] - 2026-03-17

### Added
- Snapchat image→video functional tests: single crop, single rotate, slideshow crop, slideshow rotate
- WebView platform posting tests split by platform: FetLife (text/picture/video composers), Fansly (text injection), OnlyFans (auth), Snapchat (page load)
- Shared `webview_helpers.py` module for QWebEngineView test utilities
- Troubleshooting section in `docs/FUNCTIONAL_TESTING.md` for WebView test issues

### Fixed
- QWebEngineView fatal abort in WSL offscreen mode: store QApplication at module level to prevent garbage collection, disable Chromium sandbox/GPU
- FetLife text post submit test now accepts redirect to `/posts` feed (FetLife does not redirect to individual post URL)
- FetLife `TEXT_SELECTOR` updated for TipTap/ProseMirror editor (`div.tiptap.ProseMirror[contenteditable="true"]`)
- mypy `annotation-unchecked` warnings in `main_window.py` (added `-> None` return type to `_test_connections`)

## [1.7.2] - 2026-03-17

### Fixed
- Installer no longer flashes a command window when killing a running GaleFling process (switched `ExecWait` to `nsExec::ExecToStack` for the `taskkill` call)
- Installer registry version strings were stale at 1.6.3; now written dynamically with the current version

## [1.7.1] - 2026-03-17

### Added
- WebView platform functional tests (`test_webview_sessions.py`): session cookie validation for Snapchat, OnlyFans, Fansly, and FetLife
- `GALEFLING_DATA_DIR` env var support for pointing functional tests at WebView cookie databases
- "Export Test Config" button in Settings > Advanced to export all credentials as a `.env` file for functional tests
- `galefling_data_dir` pytest fixture in functional test conftest

### Fixed
- Suppressed third-party deprecation warnings in functional tests (httpx `content=<...>` from atproto, `imghdr` from tweepy) via `filterwarnings` in `pyproject.toml`

## [1.7.0] - 2026-03-16

### Added
- Functional test suite under `tests/functional/` for real API and media processing validation:
  - Bluesky: auth, text posts, URL facets, image/video upload, character limit enforcement
  - Twitter: auth (v2 + v1.1), text posts, image/video upload, character limit enforcement
  - Instagram: auth, 3-step Graph API image posting workflow
  - Media processing: image resize/conversion/compression and video processing across all platform specs
- `functional` pytest marker in `pyproject.toml` for test separation
- `make test-functional` Makefile target for local credential-based test runs
- `.env.example` template for functional test credentials
- CI workflows (`ci.yml`, `release.yml`) now exclude functional tests via `-m "not functional"`

### Changed
- `make test-cov` now excludes functional tests by default to prevent CI failures
- `docs/FUNCTIONAL_TESTING.md` rewritten as a setup and usage guide (was a planning document)

## [1.6.3] - 2026-03-10

### Added
- New documentation set under `docs/` for long-form agent references:
  - `architecture-overview.md`
  - `platform-specs.md`
  - `media-processing.md`
  - `build-and-release.md`
  - `threads-integration.md`
- Expanded automated tests for preview workers, main-window flows, setup-wizard pages, and downloader worker edge cases.

### Changed
- `AGENTS.md` was compacted and reorganized for stronger instruction salience, with explicit mandatory agent rules and a clearer release-checklist trigger phrase.
- Coverage increased to 87% overall, with major gains in:
  - `src/gui/main_window.py` (82%)
  - `src/gui/image_preview_tabs.py` (91%)

## [1.6.2] - 2026-03-10

### Added
- Qt message handler instrumentation at startup, so Qt warnings/critical/fatal messages are captured in GaleFling logs for post-crash diagnostics.
- WER report collection for `Send Logs to Jas`, including both user-level (`%LOCALAPPDATA%`) and machine-level (`%PROGRAMDATA%`) WER archives/queues.
- Lambda attachment handling for `wer_reports`, allowing WER payloads to be included with log bundles.

### Changed
- Preview dialog shutdown is now non-blocking with a timeout fallback, so closing preview no longer waits indefinitely when background preview workers are still winding down.

### Fixed
- Crash diagnostics now retain more native context around Qt/WebEngine/QtMultimedia failures, improving supportability for uncaught native exceptions.

## [1.6.1] - 2026-03-10

### Fixed
- Attaching a MOV video no longer disables most platforms. Any video format that ffmpeg can convert to MP4 (MOV, AVI, MKV, WEBM) is now treated as compatible with any MP4-supporting platform — conversion happens automatically at post time, as it already did for MP4 with dimension/duration issues.
- `validate_video` no longer rejects convertible video formats for platforms that support MP4.
- `validate_image` no longer rejects static images by source format; PIL auto-converts to a supported format during processing. Animated GIFs on non-GIF platforms are still correctly rejected.

## [1.6.0] - 2026-03-10

### Added
- Threads platform support (WebView tier) — log in via the embedded browser during setup and GaleFling will pre-fill post text. Up to 2 accounts. Text limit: 500 characters; images up to 10 MB (JPEG, PNG, GIF); videos up to 1 GB MP4 (5 min).
- `TH-AUTH-INVALID`, `TH-AUTH-EXPIRED`, and `TH-RATE-LIMIT` error codes with user-friendly messages.

### Notes
- Threads text pre-fill selector and session cookie names are placeholder values pending empirical verification. See AGENTS.md § "Threads Platform — Data Collection Required" for setup steps. All other Threads infrastructure (setup wizard, session detection, result building, image/video processing) is fully wired.

## [1.5.16] - 2026-03-10

### Added
- Video attachment summaries in the preview header now include format, resolution, framerate, and duration.
- `Test Connections` now executes API-platform checks in parallel while keeping one-at-a-time execution per platform group.

### Changed
- Snapchat preview now shows a single attachment tab when multiple images are converted to one Snapchat video output.
- Snapchat crop/rotate handling control is now shown for single-image Snapchat posts.
- Video preview `Changes` now reports only fields that actually changed during processing.
- Help menu entries are now ordered alphabetically.

## [1.5.15] - 2026-03-10

### Added
- Snapchat composer control for multi-image handling with two modes: `Use first image only` and `Create slideshow video`.
- Snapchat multi-image slideshow conversion pipeline with ffmpeg crossfade transitions.
- Persisted Snapchat multi-image mode in app config, exposed directly in the composer.
- Advanced setting for preview-processing worker count (`Preview workers`) to control parallel preview jobs.
- About dialog acknowledgement of engineering contributions from Claude and Codex.

### Changed
- Snapchat is no longer disabled when multiple static images are attached; GaleFling now converts according to the selected composer mode.
- Snapchat image-to-video conversion now respects landscape handling mode (`crop` or `rotate`) for landscape source images.
- WebView Snapchat post preparation now uses a single converted media asset for multi-image modes.
- Main window minimum size and default window geometry were increased to better fit expanded composer controls.

## [1.5.14] - 2026-03-10

### Added
- Composer-level Snapchat landscape handling control (`Crop to vertical` or `Rotate to vertical`) that appears when Snapchat is selected with a single landscape video.
- Persisted Snapchat landscape mode preference in app config, while keeping the control directly in the composer.
- Richer video preview change summary reporting whether output length was clipped, resolution changed, file size changed, and format changed.

### Changed
- Snapchat landscape-video processing now applies the selected mode:
  - `crop`: center-crops to portrait framing.
  - `rotate`: rotates to portrait framing.
- Already-vertical source videos skip Snapchat reframing and keep no-op behavior when otherwise within limits.

### Fixed
- Video preview details now make conversion differences explicit instead of only showing before/after metadata blocks.

## [1.5.13] - 2026-03-10

### Added
- Video preview playback controls (play/pause, seek slider, time display, and fullscreen toggle) when Qt multimedia playback is available.
- Advanced setting `WebView compatibility mode` to disable GPU acceleration at startup (`QTWEBENGINE_CHROMIUM_FLAGS=--disable-gpu`) for unstable Chromium environments.
- Snapchat-specific WebView page safety tuning that disables WebGL and accelerated 2D canvas in the embedded browser page.
- Coverage for compatibility-mode startup flags, Snapchat safe page settings, and no-op video conversion behavior.

### Changed
- Video processing now skips conversion when media already meets the target platform's format, dimensions, duration, and file-size limits.
- Settings dialog default size increased to better fit expanded per-platform controls.
- Preview helper text now says aspect ratios are preserved as best as possible within platform limitations.

### Fixed
- ffmpeg/ffprobe commands now run with hidden process flags on Windows to prevent terminal window popups during processing.
- Video test fixture generation now uses the same hidden ffmpeg invocation path, avoiding transient ffmpeg flashes during local test runs on Windows.

## [1.5.12] - 2026-03-10

### Changed
- `Test Connections` now disables any platform account that fails its connection test, so failed accounts are immediately removed from enabled/selected posting targets.

### Fixed
- WebView/API connection failures no longer leave the corresponding platform visually enabled after a failed test run.
- Account `enabled` state is now respected when computing platform availability in the main composer view.

### Added
- Persisted account enable/disable support in `AuthManager` via `set_account_enabled`.
- Tests covering account-enabled persistence and connection-test-driven platform disabling.

## [1.5.11] - 2026-03-10

### Added
- Real WebView `Test Connections` checks now load a platform composer URL with that account profile's persisted cookies and detect login-page redirects as expired sessions.
- Always-on connection-test logging for WebView platforms (start, page hits, login redirect detection, finish) with privacy-safe URL sanitization.
- Additional `main.py` bootstrap/error-path tests, increasing `src/main.py` coverage from 58% to 92%.

### Changed
- FetLife composer routing now supports all three posting modes:
  - text-only: `https://fetlife.com/posts/new?source=Feed`
  - image: `https://fetlife.com/pictures/new?source=Main+Navigation`
  - video: `https://fetlife.com/videos/new?source=Main+Navigation`
- FetLife media+text behavior now warns like Snapchat only when media is attached; text-only FetLife posts remain fully supported.
- WebView diagnostic instrumentation expanded in debug mode with navigation source tracking (click/form/history/reload/redirect), load lifecycle events, JS console forwarding, and renderer PID changes.

### Fixed
- WebView renderer-process failures that blank out the embedded browser pane are now explicitly logged (page-level and view-level termination signals with status/exit code/current URL).
- Lint mypy “annotation-unchecked” notices removed by adding concrete type annotations across config/composer/selector/auth/settings/main-window methods.

## [1.5.10] - 2026-03-09

### Added
- WebView platform tabs in Settings now include per-account **Open Login Window** and **Reset Session Cookies** actions, so login/session debugging no longer requires rerunning setup.
- Tests covering settings login-window/session-reset actions, per-platform auth-cookie login detection, FetLife login/media URL handling, and updated preview behavior.

### Changed
- Setup wizard and settings login windows now navigate to each platform's login flow (`navigate_to_login`) instead of always opening composer URLs.
- OnlyFans, Fansly, and FetLife session detection now keys off verified auth cookies from real browser profiles:
  - OnlyFans: `auth_id`, `sess`
  - Fansly: `fansly-d`, `CloudFront-Key-Pair-Id`, `CloudFront-Policy`, `CloudFront-Signature`
  - FetLife: `_fl_sessionid`, `remember_user_token`, `_fl_session_remember_me`
- FetLife WebView routing now uses dedicated URLs:
  - login: `https://fetlife.com/login`
  - image post: `https://fetlife.com/pictures/new?source=Main+Navigation`
  - video post: `https://fetlife.com/videos/new?source=Main+Navigation`
- Media preview popups are now user-driven (`Preview Media` or `Post Now`) and no longer auto-open during attachment add/remove or platform refresh events.
- Single-image Snapchat conversions now appear in preview as a Snapchat video tab (cached MP4 output), alongside other selected platform previews.
- Preview image/video rendering now scales dynamically when the preview dialog is resized.

### Fixed
- Removing an attachment no longer reopens media preview dialogs.
- Selecting more than four files no longer causes extra preview popups from repeated auto-preview triggers.
- Single-image preview with Snapchat selected now includes Snapchat output so conversion quality can be inspected before posting.

## [1.5.9] - 2026-03-09

### Changed
- WebView login detection now prioritizes live cookie-store events (`cookieAdded`) and keeps database polling as a lightweight fallback to reduce in-browser login lag.
- Composer media restriction notices are now displayed next to the attachment list (right side) instead of in the platform selector section.

### Fixed
- WebView session checks no longer perform retry/sleep loops on the UI thread, preventing multi-second login freezes when the Chromium cookie database is locked.
- Media preview processing now hard-caps to the configured max attachment count, preventing extra preview dialogs when too many attachments are passed in.

### Added
- Tests covering quick-return behavior for locked cookie DB session checks, cookie-event login detection in setup wizard, composer-side restriction notices, and preview dialog cap enforcement.

## [1.5.8] - 2026-03-09

### Changed
- Setup wizard WebView login dialog behavior updated: login detection now updates a visible banner but does not auto-close the dialog, so users can continue interacting with the page and close it manually.
- Setup wizard Snapchat login status now performs a delayed refresh after closing the login dialog to reduce false negatives caused by cookie-write timing.
- WebView session detection now supports retrying cookie DB reads to reduce transient `database is locked` false negatives during profile teardown.

### Fixed
- Snapchat session detection now keys off the auth-session cookie (`__Host-sc-a-auth-session`) instead of treating any Snapchat-domain cookie as a valid login.

### Added
- Tests for non-auto-closing WebView login dialog UX and delayed status refresh behavior.
- Tests for Snapchat auth-cookie-based session detection and locked-cookie-DB retry handling.

## [1.5.7] - 2026-03-09

### Changed
- Composer platform selector now sorts accounts by platform name and then account/profile label (for example, `Bluesky (jasmeralia)` before `Bluesky (jasmeralia_sfw)`), and re-sorts when profile labels change.
- Lambda log ingestion now extracts ffmpeg version from additional payload shapes (`ffmpegVersion`, `ffmpeg`, and nested metadata/client fields) before falling back to `unknown`.

### Added
- Tests for platform/account sort ordering and re-sorting after profile updates.
- Lambda tests covering ffmpeg version extraction from legacy and nested payload keys.

## [1.5.6] - 2026-03-09

### Changed
- Log upload endpoint switched from `https://galepost.jasmer.tools/logs/upload` to `https://galefling.jasmer.tools/logs/upload` in app defaults and constants.
- Infrastructure deployment references updated to `galefling.jasmer.tools` in CloudFormation template and deploy script notes.

## [1.5.5] - 2026-03-09

### Added
- Help menu option **Open Log Directory** to open the local logs folder in Explorer/File Manager.
- Update dialog tests for compare-link URL rendering with `...` and startup update acceptance flow.

### Changed
- About dialog closing copy softened from a personal dedication to neutral public wording.
- AGENTS release checklist now requires explicit user confirmation before minor-version bumps.

### Fixed
- Release notes link rendering now preserves full plain URLs that include `...` segments (for GitHub compare links).
- Startup update flow now checks `QDialog.DialogCode.Accepted` correctly instead of `dialog.Accepted`, preventing crash on retry after canceled installer.

## [1.5.4] - 2026-03-09

### Added
- WebView cookie export support in Settings for Snapchat, OnlyFans, Fansly, and FetLife.
- Per-platform JSON export with account-level cookie DB path, filtered cookie rows for platform domains, cookie counts, and export timestamp.

### Changed
- Added tests for WebView cookie export data construction and no-cookie warning behavior.

## [1.5.3] - 2026-03-09

### Added
- Log upload version sanity cutoff in Lambda (`minimum supported app version: 1.5.1`) to reject outdated clients before ingesting logs.

### Changed
- App-side log uploader now detects cutoff rejection (`HTTP 426`, `LOG-CLIENT-TOO-OLD`) and tells users to upgrade, retest, then re-submit logs.
- Added tests for Lambda version cutoff and uploader upgrade guidance behavior.

## [1.5.2] - 2026-03-09

### Added
- Automatic static image format conversion to match per-platform supported image formats during preview and posting (for example, WEBP to PNG/JPEG).
- Static image to MP4 conversion path for Snapchat web when exactly one image is attached.
- Tests covering format-convertible media restrictions and Snapchat single-image conversion behavior.
- ffmpeg runtime-version reporting: Help > About now displays the probed ffmpeg binary version, and log uploads include the same ffmpeg version in Lambda email metadata.

### Changed
- WebView posting now prefers platform-specific processed media paths when available.
- `.gitignore` now ignores both `logs/` and `logs` to cover directory and symlink setups.

### Fixed
- Platform format restriction logic now keeps platforms enabled when static image conversion is possible instead of over-restricting on unsupported input format.

## [1.5.1] - 2026-03-09

### Added
- Multiple media attachment support in posting flows (up to 4 images on platforms that allow it).
- Attachment-count platform restriction notices when selected media exceeds platform limits.

### Changed
- Unified platform posting APIs to accept `media_paths` lists across API and WebView implementations.
- Draft save/restore now persists `media_paths` and `processed_media` with backward compatibility for legacy draft keys.

### Fixed
- Multi-media preview caching now indexes by attachment position, preventing false "processed" states when earlier attachments fail.
- NSIS installer registry version fields now match the current app version.

## [1.5.0] - 2026-03-09

### Added
- Video support: resize, compress, and trim videos per platform specifications using bundled ffmpeg (H.264 + AAC MP4).
- Video preview in the media preview dialog with thumbnail extraction and processing metadata.
- Per-platform video specs: max dimensions, file size, duration, and supported formats for all 7 platforms.
- Snapchat video-only enforcement: attaching an image automatically disables Snapchat (stories only support video).
- Text warning for platforms that don't support text (e.g., Snapchat): shows a notice when text is entered.
- Video format restriction: platforms that don't support the attached video format are automatically disabled.
- Third-party license notice for bundled GPL-licensed ffmpeg binary.

### Changed
- "Image" labels in the composer updated to "Media" to reflect image + video support.
- Platform specifications now include video fields (`supported_video_formats`, `max_video_dimensions`, `max_video_file_size_mb`, `max_video_duration_seconds`, `supports_images`, `supports_text`).

## [1.4.0] - 2026-03-09

### Added
- Animated GIF support for Twitter: multi-frame resize/compression preserves animation, durations, and loop count.
- Image format-based platform restriction: when an attached image uses a format not supported by all platforms (e.g. GIF, WEBP), unsupported platforms are automatically disabled with a clear warning notice explaining why.

### Fixed
- Processed image temp files now use correct extensions (.gif, .webp, .png) instead of always defaulting to .jpg.

## [1.3.2] - 2026-03-07

### Fixed
- Release workflow no longer depends on Chocolatey for NSIS installation; it now downloads NSIS directly and runs `makensis` from PATH.

## [1.3.1] - 2026-03-07

### Fixed
- Resolve `mypy` `union-attr` failure in `PlatformSelector` by guarding nullable account lookups before reading `platform_id`.

## [1.3.0] - 2026-03-07

### Changed
- Settings window now has separate tabs for each platform instead of a single Accounts tab.

### Fixed
- Platform checkboxes in the composer can now always be unchecked, even when the platform is unavailable. Only checking (enabling) is blocked when credentials are missing.

## [1.2.0] - 2026-03-07

### Added
- Export Twitter credentials to JSON file from Settings > Accounts tab (includes app credentials and both account tokens).

### Fixed
- WebView login detection in setup wizard now trusts the dialog's login result instead of re-checking the cookie database, which could fail if QWebEngineProfile hadn't flushed cookies to disk yet.

## [1.1.0] - 2026-03-06

### Added
- Second Bluesky account support (`bluesky_alt`, max_accounts raised to 2).
- Minimize/maximize buttons on SetupWizard, WebViewPanel, and WebViewLoginDialog.
- WebView windows (posting panel, login dialog) default to maximized with compact headers.
- Auto-detect login in setup wizard WebView pages (polls cookies, auto-advances on success).
- Twitter PIN flow browser hint in setup wizard and settings dialog.
- `docs/TWITTER.md` — full Twitter developer portal and PIN flow setup guide.
- `docs/INSTAGRAM.md` — Instagram Graph API credential setup guide.
- Platform-specific setup guides linked from README.

### Fixed
- Bluesky alt account now authenticates correctly via factory (account_key derived from account_id).
- Bluesky accounts are now registered in accounts_config.json on save (setup wizard and settings).
- Bluesky logout now removes the account from accounts_config.json.

## [1.0.4] - 2026-02-21
- Fix posting and log uploader crashes in the main window.
- Add Twitter PIN flow with support for a second account in setup/settings.
- Add WebView login to the setup wizard and validate cookie-based sessions.

## [1.0.3] - 2026-02-21
- Install Qt system libraries in CI to prevent `libEGL.so.1` import errors.

## [1.0.2] - 2026-02-21
- Ensure CI and release workflows always generate JUnit XML for Codecov test results.

## [1.0.1] - 2026-02-21
- Fix ruff formatting across GUI and tests.

## [1.0.0] - 2026-02-20

### Phase 1 Complete - Multi-Account & WebView Platforms

This is a major release introducing multi-account support, 5 new platforms, and WebView integration for browser-based posting.

#### Added
- **Multi-Account Support**: Support for up to 2 accounts per platform (Twitter, Instagram, Snapchat)
- **New Platforms**:
  - Instagram (Graph API, 2 accounts)
  - Snapchat (WebView, 2 accounts)
  - OnlyFans (WebView, Cloudflare-aware)
  - Fansly (WebView, Cloudflare-aware)
  - FetLife (WebView)
- **WebView Infrastructure**: Browser-based posting with pre-filled composer and per-account session isolation
- **Twitter PIN Flow**: OAuth 1.0a PIN-based authorization for multi-account setup
- **Two-Tier Posting**: API platforms post silently, WebView platforms open confirm-click panel
- **Account Management**: accounts_config.json for account metadata, per-account keyring storage
- **WebView Panel**: Tabbed browser interface for manual post confirmation on WebView platforms
- **Enhanced Results Dialog**: Shows "Posted (link unavailable)" and "Not confirmed" states for WebView platforms
- **Dynamic Platform Selector**: Account-based checkboxes with profile names (e.g., "Twitter (rinthemodel)")
- **Updated Setup Wizard**: Multi-page setup for all 7 platforms with account labeling
- **Enhanced Settings Dialog**: Account management, Instagram credentials, WebView profile names

#### Changed
- **Migrated to PyQt6** from PyQt5 (all source and tests updated)
- **Refactored auth_manager.py**: Account-based API, backward compatible with Phase 0
- **Updated PlatformSpecs**: Added max_accounts, api_type, requires_user_confirm, has_cloudflare fields
- **Updated PostResult**: Added account_id, profile_name, url_captured, user_confirmed fields
- **Platform selector**: 2-column grid layout for 10+ accounts
- **Post composer**: Dynamic character counters per platform type
- **Image preview tabs**: Uses PLATFORM_SPECS_MAP for all 7 platforms
- **Main window**: Two-tier posting flow (API + WebView)

#### Technical
- **Test Suite**: 168 tests (up from 120), 71% coverage
- **New Test Files**: test_auth_manager_accounts.py, test_image_processor_platforms.py, test_results_dialog_webview.py, test_instagram.py, test_webview_platforms.py
- **Error Codes**: Added IG-AUTH-INVALID, IG-AUTH-EXPIRED, IG-RATE-LIMIT, WV-LOAD-FAILED, WV-PREFILL-FAILED, WV-SUBMIT-TIMEOUT, WV-SESSION-EXPIRED, WV-URL-CAPTURE-FAILED
- **Dependencies**: Added PyQt6-WebEngine>=6.6.0, facebook-sdk>=3.1.0
- **Build System**: Updated build.spec for PyQt6 + WebEngine hidden imports

#### Notes
- SuicideGirls platform deferred to future release
- Phase 0 auth files (twitter_auth.json, bluesky_auth.json) automatically migrate on first launch
- WebView URL capture is best-effort; "link unavailable" is normal for SPA platforms

## [0.2.118] - 2026-02-20
- Add additional main window tests for update flow and message box theming.
- Expand action logging coverage and improve dialog tests.

## [0.2.117] - 2026-02-20
- Apply consistent themed message boxes across the main window.
- Simplify setup wizard styling to reduce access violations.
- Update setup wizard tests to match new styling approach.

## [0.2.116] - 2026-02-20
- Apply themed message boxes consistently (clear logs, logs cleared, warnings).
- Add test coverage for themed no-update and connection dialogs.

## [0.2.115] - 2026-02-20
- Theme the no-updates dialog title bar.
- Update the update dialog button to “Download and Install”.
- Defer setup wizard opening to reduce access violations and log more markers.
- Add tests for new update dialog button text and no-updates theming.

## [0.2.113] - 2026-02-20
- Add menu action logging and a log entry after clearing logs.
- Add setup wizard debug instrumentation and fatal log markers.
- Add menu logging test coverage and update AGENTS menu logging note.

## [0.2.114] - 2026-02-20
- Defer setup wizard opening, add more fatal markers, and expand wizard logging.
- Log user actions for posting, test connections, and image attachments.
- Add tests for action logging and adjust setup wizard logging test.

## [0.2.112] - 2026-02-20
- Center the About icon and improve log clearing for fatal crash logs.
- Add file-handle compatibility to fatal crash logging.
- Update release workflow badge formatting.

## [0.2.111] - 2026-02-20
- Fix bundled resource lookup for frozen builds (icon.png now resolves correctly).
- Skip title bar theming on the setup wizard to avoid Win11 access violations.
- Include fatal/crash logs in log uploads and clear them via Help → Clear Logs.
- Prefix fatal error logs with timestamps.

## [0.2.108] - 2026-02-20
- Wire APP_ORG into app metadata and capture unhandled exceptions in logs.
- Ensure update/download dialogs apply theme to title bar.
- Add test coverage for themed update download dialogs.
- Update build badges to shields.io.

## [0.2.107] - 2026-02-20
- Update build/CI badges to track the correct workflow status.

## [0.2.106] - 2026-02-20
- Ensure About dialog icon renders reliably.

## [0.2.105] - 2026-02-20
- Apply theme settings to all dialogs, including update available.
- Add coverage for dialog theming via update check tests.

## [0.2.104] - 2026-02-20
- Expand Bluesky app password guidance (DM checkbox warning and safety notes).
- Link username instructions to Bluesky settings page.

## [0.2.103] - 2026-02-20
- Show Bluesky secondary account as “Bluesky (username)” in the composer.
- Improve setup wizard test buttons for dark theme readability.
- Make Test Connections report usernames with explicit success/failure text.
- Add tests for connection messaging and Bluesky label behavior.

## [0.2.102] - 2026-02-20
- Add About dialog icon and linkable credits.
- Add a second Bluesky account with logout actions and duplicate-check validation.
- Share Bluesky image previews between accounts.
- Improve setup wizard guidance for Bluesky app passwords.
- Expand test coverage for multi-account Bluesky and new UI behaviors.

## [0.2.101] - 2026-02-20
- Show update release notes inline with Markdown rendering and external links.
- Remove the update dialog “details” button.
- Add extensive unit tests across helpers, theming, logging, previews, settings, and platforms.
- Raise test coverage to ~76%.

## [0.2.100] - 2026-02-20
- Cache processed images across draft saves and resubmits.
- Track enabled platforms in drafts and restore cached previews.
- Add a Preview Images button that reuses cached variants.
- Skip regenerating previews when cached images exist, and clean up after success.
- Show a status message when drafts auto-save.
- Add tests for preview caching, draft persistence, and preview reopen.

## [0.2.99] - 2026-02-20
- Cache processed images across draft saves and resubmits.
- Skip regenerating previews when cached images exist, and clean up after success.
- Show a status message when drafts auto-save.
- Add tests for preview caching and draft persistence.

## [0.2.98] - 2026-02-20
- Require usernames for enabling platforms and handle missing username disablement.
- Reopen image previews when enabling a new platform with an attached image.
- Add tests for preview generation and username requirements.

## [0.2.97] - 2026-02-20
- Require usernames for platform enablement alongside API credentials.
- Add tests to ensure missing usernames disable platforms.

## [0.2.96] - 2026-02-20
- Display optional platform usernames in the selector and account settings.
- Add regression tests for theme label styles and username formatting.

## [0.2.95] - 2026-02-20
- Use theme-aware label colors for the main composer and platform selector.

## [0.2.94] - 2026-02-20
- Upload Codecov test results via the Codecov test-results action.
- Move Codecov uploads to v5 for CI and release workflows.

## [0.2.93] - 2026-02-20
- Add a separate badge for release build status alongside CI.

## [0.2.92] - 2026-02-20
- Add a CI workflow that uploads coverage on branch pushes/PRs.
- Point the build badge to the CI workflow.

## [0.2.91] - 2026-02-20
- Ignore coverage/test artifacts and remove generated files from the repo.

## [0.2.90] - 2026-02-20
- Generate JUnit XML alongside coverage in `make test-cov`.
- Enable verbose Codecov upload logging to aid troubleshooting.

## [0.2.89] - 2026-02-20
- Add dev dependency stubs and fix mypy errors in core, GUI, and platform code.
- Run `make lint` using the project virtualenv.

## [0.2.88] - 2026-02-20
- Add lint/test steps to the release checklist.
- Run `make lint` as part of the release process.

## [0.2.87] - 2026-02-20
- Run mypy as part of the lint target.

## [0.2.86] - 2026-02-20
- Match the Test Connections button style to Post Now.
- Keep test/attach actions disabled when no platforms are enabled.

## [0.2.85] - 2026-02-20
- Prevent update dialog tests from hanging in CI.

## [0.2.84] - 2026-02-20
- Force Qt tests to run offscreen in CI to avoid headless crashes.

## [0.2.83] - 2026-02-20
- Allow manually dispatching the release workflow against a specific tag.
- Upload Codecov coverage only when a token is configured without invalid workflow syntax.

## [0.2.82] - 2026-02-20
- Bump version for release workflow rerun.

## [0.2.75] - 2026-02-19
- Use the latest release (including prereleases) as the previous release for notes.
- Force the setup wizard header and button panels to a mid-grey background in dark mode.

## [0.2.76] - 2026-02-19
- Disable platform options and counters when credentials are missing or unchecked.
- Skip image processing for disabled platforms and disable posting when nothing is enabled.
- Update About dialog copyright line to include Winds of Storm.

## [0.2.78] - 2026-02-19
- Add additional GUI and updater tests for platform gating, updates, and dialogs.
- Add coverage reporting in CI and badges in the README.
- Move developer documentation to docs/CONTRIBUTING.md and simplify README for end users.

## [0.2.81] - 2026-02-19
- Show release notes in update prompts for more context.

## [0.2.80] - 2026-02-19
- Add roadmap documentation and link docs from the README.

## [0.2.79] - 2026-02-19
- Skip Codecov upload when no token is configured to avoid CI failures.

## [0.2.77] - 2026-02-19
- Disable attach/post buttons when no platforms are checked.
- Add GUI tests for platform enable/disable state and counters.

## [0.2.74] - 2026-02-19
- Force wizard header/button widgets to adopt theme colors via object names.

## [0.2.73] - 2026-02-19
- Label update prompts as beta or stable releases.

## [0.2.72] - 2026-02-19
- Force theme colors on the setup wizard header and button row after widgets render.

## [0.2.71] - 2026-02-19
- Theme the setup wizard header and button panels for dark mode.

## [0.2.70] - 2026-02-19
- Rename the prerelease update toggle to "Enable beta updates".

## [0.2.69] - 2026-02-19
- Add a prerelease update toggle and optionally include prereleases in update checks.
- Publish GitHub releases as prereleases instead of drafts.

## [0.2.68] - 2026-02-19
- Launch the app from the installer without elevation.
- Abort with a fatal error if the app is started as administrator.

## [0.2.67] - 2026-02-19
- Theme the setup wizard button row and title bar to match the active palette.
- Stop auto-launching the app from the installer finish page to avoid elevated runs.

## [0.2.66] - 2026-02-19
- Force the setup wizard pages to use the active theme background.

## [0.2.65] - 2026-02-19
- Regenerate the Windows ICO from the high-resolution PNG.

## [0.2.64] - 2026-02-19
- Launch the installer with a direct UAC prompt using ShellExecute.

## [0.2.63] - 2026-02-19
- Apply the active theme consistently in the setup wizard.
- Add a Settings menu action to rerun the setup wizard.

## [0.2.62] - 2026-02-19
- Apply the active theme to the setup wizard.
- Trigger UAC elevation when launching the installer from the auto-updater.

## [0.2.61] - 2026-02-19
- Upload installer assets from any path and log what the release job finds.

## [0.2.60] - 2026-02-17
- Remove portable zip files before attaching release assets.

## [0.2.59] - 2026-02-17
- Ensure release job downloads artifacts without an extra subfolder so installer uploads succeed.

## [0.2.58] - 2026-02-17
- Fix NSIS output path so the installer writes into the build directory.

## [0.2.57] - 2026-02-17
- Write the NSIS installer output into the build directory so releases pick it up.

## [0.2.56] - 2026-02-17
- Keep the portable zip build but exclude it from release artifacts.

## [0.2.55] - 2026-02-17
- Launch the installer via a helper script that waits for the app process to exit.

## [0.2.54] - 2026-02-17
- Retry process termination before installing, and fail with a clear message if the app stays running.

## [0.2.53] - 2026-02-17
- Launch the updater installer as a detached process and quit the app immediately.
- Force-kill the running app before installer file copy.

## [0.2.52] - 2026-02-17
- Add a View menu action to revert to the system theme preference.

## [0.2.51] - 2026-02-17
- Add View menu actions to toggle Light/Dark mode and persist the choice in settings.

## [0.2.50] - 2026-02-17
- Apply a dark Windows title bar when the OS prefers dark mode.

## [0.2.49] - 2026-02-17
- Rebrand GalePost to GaleFling across the app, build outputs, and docs while keeping the log endpoint on `galepost.jasmer.tools`.

## [0.2.48] - 2026-02-14
- Verify auto-update installer size against the release asset before launching.

## [0.2.47] - 2026-02-14
- Validate auto-update installer downloads before launching them.

## [0.2.46] - 2026-02-14
- Include hostname/username/os version in log upload emails and use hostname in subject.

## [0.2.45] - 2026-02-14
- Clear and reset the active log file when using Help > Clear Logs.

## [0.2.44] - 2026-02-14
- Add a Help menu action to clear saved logs and screenshots.

## [0.2.43] - 2026-02-14
- Promote image preview file path logs to info level for better visibility.

## [0.2.42] - 2026-02-14
- Expand Pillow debug logging with input/output paths and exceptions.
- Clear the composer after successful posts.

## [0.2.41] - 2026-02-14
- Fix SES raw email submission for log attachments.

## [0.2.40] - 2026-02-14
- Keep the image preview OK button disabled until all previews finish successfully.

## [0.2.39] - 2026-02-14
- Expand the release checklist to cover all version references.
- Document the updated SES sender address.

## [0.2.38] - 2026-02-14
- Bundle the Python runtime DLL explicitly in Windows builds to prevent missing DLL errors.

## [0.2.37] - 2026-02-14
- Send log uploads as SES email attachments instead of storing in S3.
- Drop S3 dependencies from the log upload infrastructure.

## [0.2.36] - 2026-02-14
- Simplify log upload diagnostics to only include OS platform details.
- Improve Windows 11 detection for OS platform reporting.
- Remove redundant OS fields from log upload payloads and emails.

## [0.2.35] - 2026-02-14
- Update deploy helper to reference SES sender morgan@windsofstorm.net.
- Include region/profile in printed AWS CLI follow-up commands.

## [0.2.34] - 2026-02-14

### Changed
- SES sender default updated to morgan@windsofstorm.net

## [0.2.33] - 2026-02-14

### Fixed
- Installer now closes any running GaleFling instance before copying files
- Update download now exits the app after saving drafts

## [0.2.32] - 2026-02-14

### Changed
- Linting now runs shellcheck on all scripts

## [0.2.31] - 2026-02-14

### Changed
- Added shellcheck to linting and fixed deploy script warnings

## [0.2.30] - 2026-02-14

### Changed
- Suppressed a benign shellcheck warning in the deploy script

## [0.2.29] - 2026-02-14

### Changed
- Deploy script now derives AWS region from the ACM certificate ARN
- Release checklist notes that new scripts should be included in linting/testing

## [0.2.28] - 2026-02-14

### Changed
- CloudFormation no longer assumes Route53; deploy script supports AWS profiles and waits for stack completion
- Stack outputs now include the CNAME target for manual DNS setup

## [0.2.27] - 2026-02-14

### Changed
- Log upload error details now include OS info, hostname, and username by default
- Log uploader payload includes OS details for the backend

### Added
- Lambda tests cover OS metadata fields

## [0.2.26] - 2026-02-14

### Changed
- Log upload error details now include hostname and username (user notes removed)

## [0.2.25] - 2026-02-14

### Changed
- Log upload failure details now include timestamps, exception info, and user notes

## [0.2.24] - 2026-02-14

### Added
- Tested release notes generation script used by GitHub Actions

### Fixed
- Release notes script now handles missing previous tags without including extra sections

## [0.2.23] - 2026-02-14

### Added
- Release notes extraction moved into a tested script

### Fixed
- Draft release notes no longer error in CI when parsing changelog

## [0.2.22] - 2026-02-14

### Added
- Verbose log upload failure details with copy-to-clipboard option

### Changed
- Draft release notes now reliably include changelog sections between the current and last published release

## [0.2.21] - 2026-02-14

### Changed
- Draft release notes now include only the changelog sections between the current tag and last published release
- Removed redundant commits list from release notes (full changelog link remains)

## [0.2.20] - 2026-02-14

### Changed
- Release assets now omit the standalone `GaleFling.exe` (installer + portable zip only)

## [0.2.19] - 2026-02-14

### Changed
- Draft release notes now include all changelog sections since the last published release

## [0.2.18] - 2026-02-14

### Fixed
- Logs now write to the user profile instead of Program Files

### Added
- Installer now shows MIT license, optional desktop shortcut, and launch-on-finish

## [0.2.17] - 2026-02-14

### Fixed
- Installer now requires admin privileges and installs under Program Files correctly

## [0.2.16] - 2026-02-14

### Fixed
- Release workflow now uploads and attaches the NSIS installer from the build output path

## [0.2.15] - 2026-02-14

### Fixed
- Draft releases now attach installer and portable zip assets
- Release notes now compare against the last published release (not the last tag)

## [0.2.14] - 2026-02-14

### Added
- Required user description when sending logs; lambda stores it and includes it in email
- Tests for the log upload lambda

### Changed
- Image preview dialog now includes Cancel and only enables OK when all resizes finish

### Fixed
- Release assets now attach installer and portable zip correctly

## [0.2.13] - 2026-02-14

### Changed
- Image preview OK button now waits for all selected platform resizes to finish

## [0.2.12] - 2026-02-14

### Fixed
- GHA NSIS build now resolves the Chocolatey install path before running `makensis`

### Changed
- Phase 2 notes now include a macOS build pipeline goal

## [0.2.11] - 2026-02-14

### Added
- Commit helper script to avoid shell interpolation in commit messages

### Changed
- Release checklist now references the commit helper script

## [0.2.10] - 2026-02-14

### Fixed
- Draft release titles now use a single `v` prefix

### Added
- GitHub Actions builds and uploads the NSIS installer executable

## [0.2.9] - 2026-02-14

### Fixed
- Corrected Bluesky URL regex grouping so tests pass

### Changed
- Release checklist now requires running tests after lint and before commit, and uses verbose commit messages

## [0.2.8] - 2026-02-14

### Added
- Unit test coverage for Bluesky URL facets with full paths

### Fixed
- Bluesky link facet detection now includes full URL paths

### Changed
- Renamed CLAUDE.md to AGENTS.md and updated release workflow notes

## [0.2.7] - 2026-02-14

### Fixed
- Bluesky link facet detection now includes full URL paths

## [0.2.6] - 2026-02-14

### Fixed
- Bluesky post timestamps no longer rely on removed client internals
- Apply Windows dark mode palette when the system prefers dark

## [0.2.5] - 2026-02-14

### Added
- Image processing progress indicators in the preview dialog and posting flow
- Debug logging around image processing stages

### Changed
- Use system UI style to respect Windows light/dark mode
- Adjusted hint and placeholder label colors to follow system palette

## [0.2.4] - 2026-02-14

### Fixed
- Clean up temporary processed images after posting to avoid unbounded storage growth

## [0.2.3] - 2026-02-14

### Fixed
- Moved image preview processing off the UI thread to prevent hangs when attaching large images

## [0.2.2] - 2026-02-14

### Fixed
- Fixed `.gitignore` excluding `build/` directory and `*.spec` files from git, causing CI build failure

## [0.2.1] - 2026-02-14

### Changed
- Applied ruff formatting across entire codebase
- Updated git remote to new repository URL (`jasmeralia/GaleFling`)

## [0.2.0] - 2026-02-14

### Changed
- Rebranded application from "Social Media Poster" to "GaleFling"
- Repository renamed to `jasmeralia/galefling`
- Log upload endpoint moved to `galepost.jasmer.tools`
- All build artifacts now use GaleFling naming (exe, installer, portable zip)
- Windows AppData directory changed to `GaleFling`
- Updated GitHub Actions workflow for GaleFling build artifacts

### Added
- Help > About dialog with copyright, MIT license, and module credits
- LICENSE.md (MIT, Copyright Morgan Blackthorne)

## [0.1.1] - 2026-02-14

### Changed
- Migrated API domain from `crosspost.windsofstorm.net` to `social.jasmer.tools`
- Switched linting/formatting toolchain from black + flake8 to ruff
- SES sender address updated to `noreply@jasmer.tools`

### Added
- Makefile with targets for lint, test, build, and installer
- `pyproject.toml` with ruff and pytest configuration
- CHANGELOG.md for tracking release history
- README.md with full project documentation
- GitHub Actions workflow for automated draft releases on tag push

## [0.1.0] - 2026-02-14

### Added
- Initial Phase 0 implementation
- Twitter posting via Tweepy (OAuth 1.0a + v2 API)
- Bluesky posting via AT Protocol with automatic link facets
- PyQt5 GUI with post composer, live character counters, and platform selection
- Tabbed image preview dialog with per-platform resize/compression
- Image processing pipeline (RGBA conversion, LANCZOS resize, iterative compression)
- Results dialog with clickable post URLs and copy buttons
- Error code system (PLATFORM-CATEGORY-DETAIL format) with user-friendly messages
- First-run setup wizard for credential configuration
- Settings dialog (General, Accounts, Advanced tabs)
- File logging with automatic screenshot capture on errors
- Log upload to remote endpoint via HTTP POST
- Auto-update checker via GitHub Releases API
- Draft auto-save with restore prompt on restart
- CloudFormation template for AWS Lambda + API Gateway + S3 + SES backend
- PyInstaller build spec and NSIS installer script
