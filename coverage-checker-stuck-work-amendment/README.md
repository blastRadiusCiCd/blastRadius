# coverage-checker-stuck-work-amendment

This tool hardens every intake/creation point so that an item may not be created unless it carries a work_type_id, a route row in the to/from index, and a landing-confirmation mechanism. Missing any element produces refusal at entry before any record is appended.

It adds class 7 (stuck-work) to the coverage checker. Any work item in a live store whose state has not advanced inside the dwell limit for its work type, with no progress event and no parked-with-reason record, is filed through the break-filer module into the target inbox.

The tool replaces the repeated manual coverage-checker-stuck-work-amendment pass shape and the parked pipeline-stuck-detector job.

Close conditions proven by the battery:
- an unrouted/unstamped item is refused at a representative intake point
- a seeded stuck item in a fixture store produces a break-filer finding under class 7

All prose uses actor/executor/session vocabulary only.
