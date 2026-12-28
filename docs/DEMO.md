# SolarScan demo script and shot list

The three-minute film follows [the live map](https://chityalasrakshin.github.io/solarscan/) from one roof to a ward shortlist. The map uses the historical 2018 boundary for Ward 98. All estimates are provisional.

The recording uses real browser interactions on GitHub Pages. The edit adds a visible pointer traced from the mouse path, click cues, highlights, camera moves and illustrations from the pitch. The synthetic English narration ends as the CSV downloads. The final link stays on screen without narration. Optional English captions are embedded in the MP4 and supplied as a separate SRT.

## 00:00–00:17 · One household in Ameerpet

Open on the neighbourhood model from the pitch. Dissolve into the live map and move over roofs to reveal their capacity.

> If you were putting solar panels on your roof, how many would you actually need? Let's take one building in Ameerpet, Hyderabad, and see what difference the neighbours, and your electricity bill, make to that answer.

## 00:17–00:36 · Read the ward estimate

Point to the building count, hover over the monthly yield chart and select Generation. Highlight the estimated 94.75 GWh per year. Switch to the overhead view.

> This is SolarScan. Each coloured shape is one of the nineteen hundred and sixty-seven roofs we've mapped here. I'll switch to generation. If we used all the available space, these roofs could produce about ninety-five gigawatt hours a year.

## 00:36–00:55 · Find a roof

Type 551904, press Enter and follow the map to the cyan building. Point to the mapped area of 81.26 m².

> Now, let's find our building. I'll type the last six digits. Five five one, nine zero four. See that small roof in the middle? From above, it looks like there's plenty of room. It's about eighty-one square metres.

## 00:55–01:13 · Look behind the neighbours

Switch to 3D and rotate the block. The cutaway marks the same roof in orange. Compare the estimated heights of 6 m and 16.25 m. Select Shade and highlight the annual loss of 26.99%.

> But look what happens when I tilt the map. The roof is just six metres high. Next door, it's over sixteen. Over the course of a year, we estimate those taller buildings block about twenty-seven percent of the sunlight this roof would get.

## 01:13–01:33 · Compare winter shade with the annual estimate

Select 22 December 2023. Move from 09:00 to 12:00 IST and return to Annual shade loss. The selected inset stays almost fully shaded at both times (100% and 99.96%). Other roof colours change more noticeably. The annual figure measures the energy lost to shade across the weather record.

> Here's a morning in December. Watch the shadow change as I move forward to noon. For the annual estimate, we use three years of hourly weather. That way, shade on a bright afternoon counts more than shade on a cloudy one.

## 01:33–01:53 · Calculate usable area

Switch back to Capacity. Reveal the steps from the 81.26 m² footprint to 56.42 m² inside the setback, 41.19 equivalent m² after shade and 32.75 equivalent m² after the provisional obstruction allowance. The model gives 3.27 kWp.

> We also leave room around the edges, and make an allowance for things like water tanks. That allowance still needs checking on site. We're left with the equivalent of nearly thirty-three square metres in full sun. Enough for a little over three kilowatts.

## 01:53–02:12 · Use a household bill

Show the medium scenario. Scroll to the English guide and highlight the estimate of 2,904 units a year. Bring in the panel illustration and compare the benchmark cost with annual savings and surplus credits. Simple payback is 5.74 years without subsidy.

> So, should we fill the roof? Suppose your bill shows two hundred and fifty units a month. Let's try a smaller system. At two kilowatts, you'd generate around twenty-nine hundred units a year. Our estimated payback is just under six years, without a subsidy.

## 02:12–02:32 · Change eligibility, language and usage

Show the conditional 2.30-year payback for an eligible household receiving ₹60,000. Switch the guide to Telugu and select High. Highlight the new 3 kWp suggestion for 400 units per month.

> If you qualify for the residential subsidy, that could come down to a little over two years. You can read the same advice in Telugu. And if I change the monthly use to four hundred units, watch the suggested size go up to three kilowatts.

## 02:32–02:49 · Shortlist site visits

Restore Medium, reset the map, choose Payback and open Top 50. Scroll past tied results. Close the list, open Export data and choose the top-50 CSV.

> Now imagine you're planning site visits across the ward. I'll put the bill back to two hundred and fifty units, and open the payback list. Here's the shortlist. Quite a few roofs have the same payback, so I'd check access and speak to the residents before choosing one.

## 02:49–03:00 · Download and try the app

Show the CSV and GeoJSON options, then hold the QR code and link. The downloaded medium-scenario CSV contains 50 rows. At least 20 independent human measurements are still needed to check roof area.

## Credits

The 3D views use Microsoft Global ML Building Footprints and Google Research Open Buildings Temporal height estimates. Boundary and streets derive from DataMeet and © OpenStreetMap contributors. The local model uses illustrative lighting. The solar rack illustrates a system and does not specify a panel layout. See the [source register](https://github.com/chityalasrakshin/solarscan/blob/main/docs/SOURCES.md) and [assumptions](https://github.com/chityalasrakshin/solarscan/blob/main/docs/ASSUMPTIONS.md) for data licences, the RID obstruction study, weather inputs and the tariff model.
