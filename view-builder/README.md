# view-builder

The view builder consumes specifications and source data to generate view definitions, registration requests, and supporting records for the consumer.

It replaces the repeated pass shape with kind=None subject=None fingerprint=None.

The entry script (view_builder.py) parses the input specification, processes the source, executes the governance scan, and writes the output files to the specified directory. It is stdlib-only. `battery.py` exercises the real behaviour.
