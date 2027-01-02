# Floor It! • Recording sheet

Imagine a real motor inside a toy small enough to lose under the sofa. Listen for two scales. The motor tells you how hard the car is working. Little clicks, rattles and the texture under the wheels tell you it fits in a child's hand.

## Six vehicles

Each row names separately controllable sounds. The tests in the last column make it possible to review the voices one at a time. Unusual combinations are deliberate. The castings have their own little mechanisms. The racing engines give each of them a second voice.

### 01 • Button

The striped rally hatch has four plugs in a row, a small transverse engine, short wheelbase, narrow tyres, red flaps, a bank of driving lamps and a bottom-hinged boot.

| Family | Dry elements | Listen for |
| --- | --- | --- |
| Drive | Starter chatter, loping four-cylinder idle, hollow low pull, raspy middle revs, eager high buzz, overrun burble | A quick lift in pitch from a standing start. The top has some bite without a steady whistle. |
| Shift and boost | Short close-ratio shift, intake gulp on downshift, small exhaust bark on a rev, punchy boost ignition, rush, trailing pop | An audible break in torque each time the revs fall. |
| Road | Fine rolling hiss, small sidewall chirp under load, wheelspin rasp, braking scrub, flap flutter | A quick squeal as the rear lets go. Rubber quiets on a ramp. |
| Contact | Bumper tick, rally lamp chatter, paint drag, short spring rebound | A skip across boards sounds lighter than a solid broadside. |
| Bench | Door latch, hinge and padded stop, bonnet catch, boot drop, switches and lift | The side door and boot each close in one piece. |

### 02 • Special Delivery

Another small four, this time muffled by a hollow van body. Five openings, two tall rear leaves, taped parcels on the load floor and a toy rocket held by bands.

| Family | Dry elements | Listen for |
| --- | --- | --- |
| Drive | Reluctant start, puttering idle, low loaded chug, boxy midrange, breathy high exhaust, loose deceleration | A deep six with turbo breath and a longer pull than Button. The engine we imagine in the van is bigger than the casting. |
| Shift and boost | Clutch clunk, rev catch, soft parcel knock, roof rocket sputter, sustained jet, spent-air release | The rocket burns for the whole extra burst. |
| Road | Small hard wheel roll, thin corner squeak, spinning front rubber, brake scuff | The wheels break away before the contents shift. |
| Contact | Thin steel scrape and hollow slam, parcels sliding and settling, rubber band creak | A second, much quieter sound behind a hard stop. |
| Bench | Separate cargo catches, paired tin door stops, wrapped boxes, cab latch, bonnet, switches and lift | Moving just one rear door should give one latch. |

### 03 • Red Racer

Six polished intake trumpets feed a long straight-six. The tyres, suspension and pipes sit out in the air. The seat has a low screen and no side doors.

| Family | Dry elements | Listen for |
| --- | --- | --- |
| Drive | Ignition cough, uneven warm idle, rich low exhaust, building intake growl, clear singing high note, throttle-off crackle | Give the six visible trumpets the howl of one bank of a twelve-cylinder race engine. |
| Shift and boost | Mechanical gate, short torque cut, blipped downshift, exhaust snap and boost tail | A positive click against a smooth sustained note. |
| Road | Fine tread hum, progressive lateral scrub, rear-wheel spin, narrow braking squeal, air at the screen | Air takes over from rubber on a launch. |
| Contact | Exposed link tap, wire and rim ring, metal scrape, spring settle | The first audible impact lives out at the wheel. |
| Bench | Cowling catch, thin hollow shell settling, lamp switch and lift | One cowling. No cabin-door cues. |

### 04 • Grape Stomper

Two banks of four, chunky lugs, long springs and a shallow truck bed. This is the heavy, friendly one.

| Family | Dry elements | Listen for |
| --- | --- | --- |
| Drive | Slow crank, irregular V8 idle, deep loaded pulse, throaty middle, gravelly high pull, loose exhaust on lift | A rounded low note with enough texture to survive laptop speakers. |
| Shift and boost | Axle thump, wider ratio drop, grunt on the way down, boost roar and release | Weight in the initial hit, room underneath for the bass part. |
| Road | Tread blocks slapping, low rubber howl, acceleration chatter, braking shudder, grass scatter | The most conspicuous change of tread speed on a landing. |
| Contact | Heavy bumper, spring clang, long bed rattle, dragged steel, rubber bounce | The spring rings after the body stops. |
| Bench | Tailgate latch and clunk, paired cab doors, bonnet hinge, stout lift return, switch | The gate closes against the bed. |

### 05 • Tangerine

A mid-mounted six with two banks of three, a separate front boot and spare, split scissor hinges and retractable headlamps.

| Family | Dry elements | Listen for |
| --- | --- | --- |
| Drive | Fast start, V8 growl inside the little wedge, clean low pull, climbing induction, smooth high wail, receding transmission tone | It should feel expensive even when coasting. |
| Shift and boost | Quick shift snap, fast blip, intake pressure release, sharp thrust onset and air tail | The shortest interruption between gears. |
| Road | Wide smooth tread, sticky chirp, launch slip, hard braking rub, low aero hiss | Tyres hang on before a sharp breakaway. |
| Contact | Hollow shell knock, short splitter scrape, wing vibration, stiff suspension tap | Less after-rattle than the truck. |
| Bench | Scissor latch, outward swing, lifting strut, front and rear catches, headlight servo and detent | The lamps have their own little motors. |

### 06 • Top Dog

A wound spring drives three visible wheels with 18, 12 and 16 teeth. The sausage is the lid. The mustard curls, blue hubs and chrome pipes deserve some silliness.

| Family | Dry elements | Listen for |
| --- | --- | --- |
| Drive | Wind-up starter, air-cooled flat-six burble, rattly midrange, open-pipe roar | The wind-up key gives way to the ridiculous racing engine a kid hears in those three chrome pipes. |
| Shift and boost | Transmission thump, throttle blip, exhaust flutter, elastic boost release | Enough low growl to recognise Top Dog in a crowd. |
| Road | Plastic wheel buzz, rubbery corner squeak, spinning hubs, corky braking chirp | Hard little wheels on the boards. |
| Contact | Hollow plastic clop, hub tick, tin runners scraping, short coil twang | A cheerful spring recoil without changing the car's handling. |
| Bench | Mustard lid latch and soft stop, roll-driven gear mesh, switch and lift | No passenger doors. The gear train winds up as the tyres spin. |

## Playing the layers

Keep drive, rolling contact, tyre slip, bodywork, impacts and the boost separate. Fade between steady drive recordings with engine speed. Drop the load at a gear change, match revs on the way down and let the motor spin up unloaded in the air. Let go of the accelerator and the pitch should settle without braking the sound to a stop. A tyre lock, wheelspin on a start and a loaded corner need different envelopes.

A scrape is sustained rubbing with a clear end. A collision is a single transient with a quieter, different tail from the body it hits. Keep small steering corrections quiet. Every assist, brake and race result must remain readable with the audio muted. These are sound responses to play, independent of lap times and collision physics.
### From pedal to speaker

The six dry pulls in `art/audio/raw` and the transmission, wind and contact takes are original Sound generations. Their briefs are in `art/audio/dyno.json` and `art/audio/contact.json`. Read the timecodes in `tools/motors.py` for the actual edits. An exhaust note can have a much stronger second or fourth harmonic than its fundamental. Use the pulse train at the tailpipe as the clock. Follow the small pitch changes inside a take, then resample the four loops around shaft speeds of 1, 1.8, 3.24 and 5.832 times the car’s own idle. Blend them with constant power. The gear change and rev drop already come from the simulated shaft.

| Toy | Idle RPM | Redline RPM | Exhaust pulses per turn in the close mic |
| --- | ---: | ---: | ---: |
| Button | 1,250 | 7,470 | 2 |
| Special Delivery | 990 | 6,120 | 3 |
| Red Racer | 1,480 | 8,890 | 3 on one bank |
| Grape Stomper | 877 | 5,820 | 4 |
| Tangerine | 1,325 | 8,240 | 4 |
| Top Dog | 1,150 | 6,890 | 3 |

### Two drivers and the same toy

Each model gets a different imaginary racing engine. The player hears a big turbo six in a van that houses a four. The wedge's six becomes an eight. Top Dog still winds its gears on the rollers but the exhaust sounds like a flat six on the line.

For every band, `tools/induction.py` overlays the dry pull with a four-stroke exhaust cycle. The firing rate comes from the shaft RPM above. Individual cylinders have different levels and delays at the collector. Reflected pressure pulses, the length of the pipe and a little variation between cycles stop a held note from turning into one pure whistle. Red Racer uses the six outlets on the visible bank.

The independent `inlet` layer follows drive torque. Hold speed, lift, and listen for the air box to go quiet while the exhaust is still turning. It opens for boost, closes during a gear change and softens over the ramp crest. The motor, tyre and impact sounds use the same 120 Hz clock as the suspension. Hitting pause freezes the envelopes too.

Two drivers share the room. When both sit on the same side of a bend, the left driver still hears their own engine to the left of the TV. A second listener test, `python3 tools/stems.py --twins`, records each of the six mirror matches with independent solos for the two seats. It checks the energy on the near and far speaker, room for peaks and the difference when the TV plays in mono. The recordings and controls are under `target/listening/twins/`.

A slide against a wall or ramp rail plays `scrape`, following speed against the ground. A door against another moving door plays a quieter, muffled `panel`, following relative slip at contact. Neither starts another impact with every tick. On the first bend the rhythm section and guitar come up as the starting pack fades.

The start has three perspectives. The driver hears the motor under their own foot, the other seat hears its engine across the room, and up to seven rivals share a stereo starting grid. Clutch engagement hands that grid over to the closest pursuer at each ear. The launch limiter leaves a higher band of revs for the first acceleration. Listen for an audible rise with a key held, a chuff on release and the return of the tyres after every jump.

The live mix keeps one virtual listener at the centre of the sofa. Both cameras can turn or travel far apart without flipping the mix. Each seat owns named sound layers. The engine is `drive` and the engine mixer follows the ratio between the shaft RPM and that toy's idle. The blend plays the two adjacent recordings with equal power, tuning both to the same target. Repeated impact clips have their own 81 ms gap per driver. Two people choosing the same car still hear separate collisions.

Pass `--thrum-listen-only 'layer[0]:drive'` to the game while making a listening pass to hear only the left motor. Use `layer[1]:drive` for the right, or replace `drive` with `road`, `wheelspin`, `corner`, `brake`, `scrape`, `pressure` or `boost` to hear a specific response from that seat. Use the same controller file and frame plan for each pass. See `tools/geartrial.py` for complete paired drives with a `mic.csv` alongside each one.

## Bigger than the toys

A single room surrounds both drivers. Its air and distant life play once in stereo. Contact, a nearby threat and whatever the driver is doing travel with that driver's side. In solo mode the driver comes back to the middle. Louder and brighter mean nearer. The near field should always tell you which object you touched.

| Place | Bed, heard from the floor | Movement and surfaces | Landmarks and responses |
| --- | --- | --- | --- |
| The toy box and rolling road | Afternoon air by an open window | Fingertip on card, a piece put down, latch, platform, metal rollers | Snap when ready, light and dusk switches, little hand tools, the specific parts above |
| Pillow Fort | Still, sunny bedroom, outdoors just audible | Wooden boards, carpet fibres at the edge, ruler joints, cardboard flex, sound softens under fabric | A purr before the paw, a questioning mew, padded swish or swat, a run of dominoes ending in the ruler hitting wood |
| Breakfast Dash | Air from a fridge, ceramic room, dishes being put away | Tyres on harder tiles, clicks across seams, narrow ruler on the right | Apple rolling across the left lane, dull fruit on metal, quick second thud on tile |
| Dandelion Downs | Garden air, sparse birds, foliage moving | Grass brushing tyres, deeper crunch off the mown strip, boards over the bridge | Sprinkler ratchet and arc of water, close wet spray on contact, resonant beach ball |
| Up & Away | A larger playroom with a clockwork train far below | Model propeller under load, air on the wing, rising and falling wind on the stick | Wool and bead hoops, a bright response for flying through gold, a separate passing sound for a miss |
| Bubble Rapids | Enclosed tile space, a dripping tap, tiny bubbles | A small wind-up paddle and a close liquid wake, louder on the outside of a turn | Splashes on re-entry, three rubber ducklings with different squeaks and a soft bump, bubbles popping |

### The race, in play order

| Moment | Independently triggered sounds | Behaviour |
| --- | --- | --- |
| Pick | Move in the tray, select, ready, back, pause and resume | Short, low-volume, discrete. No repetitive beeps under a held stick. |
| Line up | Start, free rev, three count ticks, go | The start pitch is unmistakable over two engines. RT, W or Up on the grid revs a car without rolling. |
| Find speed | Axles, launch slip, load, shift cut, catch, intake and exhaust | The change in revs comes from vehicle speed, gearing, demand and how much weight is on the wheels. |
| Take a line | Branch surface, board joins, braking drag, cornering scrub, light rail tap, sustained scrape | Material and speed matter. One hit starts a sustained scrape. The scrape dies away on separation. |
| Go airborne | Cardboard lip, quick air lift, unloaded revs, touchdown, body response | A ramp or a raised board can unload the tyres. Contact stays quiet in flight. |
| Close a gap | Slipstream air, stronger recovery rush, close pass, charge ping, shortcut | Draft sits underneath the engine. Recovery belongs to the trailing seat. Keep the tape shortcut audible over the surge. |
| Boost | Ignition, sustained burn, pressure dump, loose fittings | The flame follows the actual charge. A short gap between squeezes leaves pressure in the pipes and gives the second squeeze a softer attack. |
| Come home | Last lap, terrace crowd, individual motor flyby, finish, camera shutter, group applause, cup result | The first driver crossing does not end the second driver’s mix. Keep results bright, short and celebratory. |

Listen at quiet laptop volume, with both drivers on the same toy, with the music muted and on headphones. During a busy race the go signal, the player's own skid, an incoming hazard and a boosted pass take priority over background detail.
Listen to the two people finishing seven seconds apart as well as a photo finish. In the first case, the sound of one car passing the line should leave room for the second player to hear their own motor. In the second, the two cars in the photograph have different engine voices. The six passing sounds use the same source performances as the loaded engines. `tools/duel.rs` accepts `late` and `one` after the course number for the longer gap and solo tests.

## Saturday Morning

The tape deck opens from the toy box with the Xbox Menu button or P. During a race, pause and choose Sound. Either person can change the shared selection. Move up and down to choose a row, then left or right to adjust. A mutes a volume and restores its previous level. On the first row choose **By room** or leave a favourite tape in for every course. The bench and starting grid leave room for the workings of the car.

| Tape | Location | BPM | What to listen for |
| --- | --- | ---: | --- |
| 01 · No School Today | Toy box | 120 | Picked bass and a dry backbeat. A quick snare fill brings in the guitar. |
| 02 · Carpet Burn | Pillow Fort | 150 | Filtered drums open up on the straight. The bass and drums take a half-time break before the guitar comes tearing back. |
| 03 · Toast to Go | Breakfast Dash | 162 | Twangy guitar, slap bass, low sax replies and a stolen piano solo. |
| 04 · Saturday Socks | Dandelion Downs | 138 | Organ and clean guitar hand the tune to each other over a springy bass line and claps. |
| 05 · Top Shelf | Up & Away | 172 | A swing band with a climbing horn figure and a break for the snare. |
| 06 · Rubber Armada | Bubble Rapids | 146 | The steel pan answers the brass. The bath turns into a samba parade. |

The full-length listening versions live under **captures/audio/Saturday Morning**. The first hook arrives earlier in the race arrangements. Each game track uses two 48 kHz stereo layers. A shared stereo mask separates bass and percussion from sustained notes using the time and frequency neighbourhood around each sound. The pitched layer is complementary, with some bleed. The two faders at unity reproduce the edited track to within PCM rounding. Both layers always have the same number of samples and identical loop points. See **evidence/score.json** for the measured join positions.

The first race downbeat follows the start signal. The tune leaves headroom for acceleration, backs off for the paw or the first finisher and opens up in the second half of a race. A pause keeps the timing running quietly underneath. A checkered flag releases the band after the crowd reacts. When two players are in very different places, both still hear one beat.

## Listening and building

Open **Floor It Sound Room.html** locally in a modern browser. It contains the six album tracks, the 270 dry game sounds and six synchronized channels from an actual two-controller Thrum replay. Music plays through to the next track. Dry loops stay on their selected sound. In Race mix, use Solo on one or several channels, bring any level down and save a stereo WAV. The mixer remembers the last fader settings where the browser permits storage.

**Floor It - Audio stems.zip** contains the lossless dry library, its CSV index, the two-layer game edits, the clock and controllers, the reference mix and six aligned channel prints. The full album in WAV and MP3 is **Floor It - Saturday Morning.zip**. These are local files. The raw source takes and service working data stay outside the listening releases.

OpenAI Sound supplied the original instrumental takes, room beds and foley sources for Floor It! The racing engines use edited recordings together with locally generated firing pulses, layered induction, mechanical resonance, filtered noise and transmission sounds. The kit also uses locally synthesized cues. The recipe works offline with the source WAVs. It makes no generation requests.

1. With the Craft Python environment, run `python tools/foley.py` to print the dry library and game score. Use `python tools/score.py --review --album` for the longer arrangements and cuts across every loop.
2. Build the game. Use `python tools/soundcheck.py --run rooms` to record the five controller scripts against the built app. Supply `--binary` to test a development build. No system sound is played.
3. Run `python tools/stems.py` from the project root after the SDK build. The listening test compiles a short drive and sends the resulting controller inputs to the binary. The same 711 frames are printed in full and with each of six folder solos. A loud residual when subtracting the channels fails the build.
4. Run `python tools/sound_room.py --pack`, then `python tools/check_sound_room.py` for offline browser tests. The player uses only the listening masters, the game WAVs, six prints and local pictures.
