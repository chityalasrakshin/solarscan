# Ameerpet field measurements

Copy each template from data/validation before entering observations. Keep
the building IDs with the measurements. Latitude and longitude locate a point
inside the source footprint. Verify the outline against the actual building.
Record the survey date, method and any mismatch in notes. Use accessible
survey locations with permission. Leave unknown values blank and document
inaccessible roofs. Never infer a field measurement from the model.

**Validation.** For each assigned building, measure the horizontal plan
dimensions of the complete roof. Sketch and split irregular outlines into
simple shapes, exclude open courtyards, and sum the non-overlapping areas
in square metres in measured_roof_m2. This compares gross footprint area
with a human reference. Keep these observations for Phase 7. Record separate
notes for merged or partial roofs.

**Calibration.** On the separate assigned buildings, draw the configured
0.75 m inward edge strip on the measured plan. Enter the remaining area
in measured_inset_m2. Within that outline, measure the combined horizontal
footprint of permanent obstructions such as tanks and stair enclosures.
Count overlaps once and enter obstructed_inset_m2. Enter zero only after
confirming an unobstructed inset. Exclude transient shadows from this measure.
Retain your dimensioned sketch with the building ID. Use the completed copy
of calibration_template.csv as the calibration input.

## When an assigned roof cannot be surveyed

Record the original ID, date and reason in your field log before visiting an
alternate (for example, denied access or an outline covering multiple buildings).
Use the paired reserve in `data/processed/survey_reserves.csv`. The rebuild
draws it from the same eligible size group and assigns it exclusively to the
same survey purpose. Select replacements before inspecting model errors or
measuring obstruction. Keep calibration and validation observations separate.

In the working copy, add an `assigned_id` column with the original ID. For
a replacement, enter its actual ID in `building_id`, copy its coordinates,
and record the reason in `notes`. Measure the actual roof. If the reserve
also fails, log both attempts and leave that slot pending for a revised
sampling plan. Retain the blank templates and the field log. Report any
nonresponse and substitutions alongside eventual validation metrics.

## Score the survey

Run from a clean checkout with completed copies kept outside the repository.

~~~sh
uv run --locked solarscan --calibration path/to/calibration.csv --validation path/to/validation.csv
~~~

Either flag works independently. A complete calibration replaces all three RID proxy values. Without it, reported technical values stay provisional. The validation flag never changes model parameters. See data/processed/validation.json for the measured count, nonresponse, reserve use, MAE, MAPE and bias. Positive bias means the footprint is too large on average. The hand-measurement comparison concerns gross horizontal area, not usable area or output. Keep names, addresses, photographs and personal bill details out of the submission.
