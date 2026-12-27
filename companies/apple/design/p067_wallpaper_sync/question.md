# p067: Cross-device wallpaper sync

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** onsite system design, round 5 of 6 | **Difficulty:** medium | **Frequency:** single report | **Reported:** Aug 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Aug 2026). Two write-ups cover this question, and they appear to describe the same interview.

## Problem

Design the feature that keeps a person's wallpaper the same on all of their devices. The person picks a new wallpaper on one device. Every other device signed in to the same account should learn about the choice, fetch the image and show it at a suitable moment. The interviewer wants a discussion, and no code is needed.

The round is about the client and the operating system. Background work, battery, network type, caching and threads matter more here than a large backend.

The feature must do the following:

1. The device where the person made the choice shows it at once. A sync failure must never undo that choice on the screen.
2. The other devices receive the choice later and converge on the same wallpaper.
3. Devices fetch likely wallpapers ahead of time, so that a switch does not wait for the network.
4. A download that stops partway continues from the finished pieces. The device keeps a record of those pieces.
5. The device notices when the server has a different version of an image, by means of a version id or an ETag.
6. The cache treats images that the person chose as more important than images that the system fetched on a guess.
7. When two devices change the wallpaper at about the same time, the last write wins.
8. Downloading and decoding stay off the main thread. The main thread only puts the finished image on the screen.

Your answer should also state what the client, the sync service, the metadata service and the object store each do. It should end with monitoring, privacy and security.

## Examples

The reports give no worked examples. These cases restate the required behavior, and the device names are only illustrative.

| Case | Situation | Expected behavior |
|---|---|---|
| Failed sync | An iPhone picks a new wallpaper while it has no network. | The iPhone shows the image now and keeps it. The other devices get it after the iPhone reconnects. |
| Prefetch | An iPad is idle, on Wi-Fi and charging. | The iPad may download wallpapers that the person is likely to pick. |
| Broken download | The network drops after some pieces have arrived. | The device later requests only the missing pieces. |
| New version | The image changes on the server during that pause. | The device drops the old pieces and fetches the new version. |
| Collision | Two devices pick different wallpapers at almost the same moment. | All devices end on one of the two, and it is the same one everywhere. |
| Full cache | The cache reaches its limit. | Images fetched on a guess leave first. The wallpaper on the screen stays. |

## Constraints

- Image files are large. A download that starts only when the person switches causes a delay that they can see.
- Prefetch runs when the device is idle, on Wi-Fi and charging. It must respect data use, battery and the speed of the app in front.
- The policy must also consider battery level, network type and the limits that the system puts on background work.
- Repeated failures use exponential backoff. The device must not retry in a tight loop.
- The reports give no numbers for users, devices, file size, cache size or latency.

You must decide and defend these points:

- the cache size, the eviction order and the pinning rule for chosen images
- the reason that eventual sync with last-writer-wins is enough
- the execution context for transfer, decode, render preparation and the final display step
- the saved progress record for pieces, and the rule that invalidates it when the version changes

## Variants

1. **Topic list version:** This write-up lists the requirements, the resource limits and the decisions above. It asks for last-writer-wins with timestamps.
2. **Interview version:** The interviewer gave a one-line prompt, and the topics came up in conversation. They were download timing, failure handling, cache rules, simultaneous changes and thread choice. The candidate expected a distributed systems round, and most of that preparation did not help.
3. **Expanded version:** A longer restatement adds the split of roles between the services, battery level, network changes, observability, privacy and security.

## Follow-ups

1. When should a device download the files?
2. What happens after a download fails, and after it fails many times?
3. How many wallpapers does the device keep, what does it evict, and are chosen ones protected?
4. What happens when several devices change the wallpaper at the same time? Trace two such changes step by step.
5. Trace a download that is interrupted and then finds a new version on the server.
6. Which thread decodes and renders the image? Name the smallest piece of work that must stay on the main thread.
7. Draw the state machine for selection, prefetch, partial download, decode, commit, failure and retry.
8. Why is strong consistency unnecessary?

## Assumptions

1. **Ordering:** The two write-ups differ on this point. The candidate said that last write wins with timestamps is enough and did not say whose clock sets them. The notes warn against trusting device clocks alone. I use a hybrid logical clock to pick the winner and a server revision to deliver changes.
2. **Owner of the feature:** It is a system component on Apple devices. It still follows the same background transfer and power rules as an app.
3. **Slots:** Each profile has a lock screen slot and a home screen slot, and each slot syncs separately.
4. **Image sources:** An image comes from the Apple catalog, which is already on the content network, or from the person's photos, which need an upload.
5. **Sizes:** A typical file is 12 MB. A person has 4 devices and changes the wallpaper twice a week. These are my planning numbers.
6. **Downloads for a real choice:** An image that the person chose on another device needs Wi-Fi but does not wait for charging. Only guesses wait for idle, Wi-Fi and charging together.
7. **Freshness goal:** For devices that are awake and on Wi-Fi, the goal is a p95 under 10 minutes. The system controls background timing, so this is a measured goal and not a promise.
8. **Opt out:** A person can turn sync off for one device, and that device then keeps its own wallpaper.
9. **Moving wallpapers:** Video and animated wallpapers are out of scope. The transfer path would be the same, but rendering would differ.
