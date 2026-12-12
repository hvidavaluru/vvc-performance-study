"""Plain-language explanations of every technical term used in the presentation script.

Written for a reader with no video-coding background. Each entry: (term as shown, regex that finds it in the script
text, explanation). Terms are detected automatically per slide (build_script.py), so every term the script uses gets
explained on the slide where it first appears and again in the A–Z glossary.
"""

TERMS = [
    # ---------------------------------------------------------------- the basics
    ("Video coding / compression", r"\b(video coding|compression|compress\w*)\b",
     "Making a video file much smaller by removing information that is repeated or that people hardly notice, so it "
     "can be stored or sent over a network."),
    ("Codec", r"\bcodecs?\b",
     "Short for coder–decoder: the method (and software) that compresses video and turns it back into pictures. VVC "
     "is a codec standard."),
    ("Encoder / decoder", r"\b(encoder|decoder|encodes?|decodes?|encoding|decoding)\b",
     "The encoder compresses the video into a file (the bitstream); the decoder reads that file and rebuilds the "
     "pictures for display. Encoding is slow and done once; decoding happens on every playback device."),
    ("Bitstream", r"\bbitstreams?\b",
     "The compressed file the encoder produces — a long sequence of bits that the decoder reads to rebuild the video."),
    ("VVC / H.266", r"\b(VVC|H\.266)\b",
     "Versatile Video Coding, the newest international video compression standard (finished July 2020). H.266 is its "
     "official ITU-T name; it is the successor of HEVC."),
    ("HEVC / H.265", r"\b(HEVC|H\.265)\b",
     "High Efficiency Video Coding, the previous standard (2013), used e.g. for 4K streaming. VVC aims at about half "
     "its bitrate for the same quality."),
    ("AVC / H.264", r"\b(AVC|H\.264)\b",
     "Advanced Video Coding (2003), the most widely used video standard (web video, Blu-ray). The 'H.264 viewing copy' "
     "of my videos is just a normal video file made so the slides can play them."),
    ("AV1", r"\bAV1\b", "A royalty-free video codec from the Alliance for Open Media (2018), a competitor of HEVC/VVC."),
    ("ITU-T / ISO/IEC / JVET", r"\b(ITU-T|ISO/IEC|JVET|Joint Video Experts Team)\b",
     "The international standards organisations behind VVC; JVET is their joint expert team that wrote the standard."),
    ("VTM (reference software)", r"\b(VTM|reference software|reference encoder)\b",
     "VVC Test Model: the official, free software encoder and decoder written by the standard's authors. It shows what "
     "the standard can do, but it is very slow — commercial encoders are much faster."),
    ("Pixel / sample", r"\b(pixels?|samples?)\b",
     "One dot of a picture. A colour pixel is stored as one brightness value and colour values; each single value is "
     "called a sample."),
    ("Luma / chroma", r"\b(luma|chroma|brightness|colour arrays?)\b",
     "Luma = brightness (the black-and-white picture). Chroma = colour information (two components, Cb and Cr). Video "
     "stores them separately because our eyes are more sensitive to brightness detail."),
    ("4:2:0", r"\b4:2:0\b",
     "A colour format where the colour (chroma) pictures have half the width and half the height of the brightness "
     "picture — colour detail is reduced because the eye barely notices."),
    ("Bit depth", r"\b(bit depth|8-bit|10-bit|10 bits|8 bits)\b",
     "How many bits store each sample: 8 bits = 256 levels of brightness, 10 bits = 1024 levels (finer steps)."),
    ("Resolution", r"\b(resolution|360p|720p|1080p|640 by 360)\b",
     "The size of a picture in pixels, e.g. 640×360 or 1920×1080 (1080p). More pixels = more detail but more data."),
    ("Frame rate / fps", r"\b(frame rate|frames per second|fps)\b",
     "How many pictures are shown per second; 50 fps = 50 pictures each second."),
    ("Frame / field / picture", r"\b(frames?|fields?|pictures?)\b",
     "A frame is one complete still image of the video. Old TV (interlaced) splits each frame into two fields — odd "
     "lines and even lines — sent one after the other. In VVC a 'picture' is whatever is coded as one unit: a frame "
     "for normal video, or a single field for interlaced video."),
    ("Progressive / interlaced", r"\b(progressive|interlaced?|interlace)\b",
     "Progressive video shows complete frames (all modern video). Interlaced video shows alternating half-frames "
     "(fields) — a technique from analogue TV."),
    ("Bitrate (kbps / Mbps)", r"\b(bitrates?|bit rate|megabits?|kilobits?|kbps|Mbps|kbit)\b",
     "How many bits per second the compressed video uses. 1 Mbps = 1 million bits per second; 1 kbit = 1000 bits. "
     "Lower bitrate = smaller file, usually lower quality."),
    ("Target bitrate", r"\btarget\b",
     "The bitrate I ask the encoder to produce; rate control then adjusts the QP to hit it."),
    ("File size / compression ratio", r"\b(file size|compression ratio)\b",
     "File size = how big the compressed video is. Compression ratio = original size ÷ compressed size (e.g. 270:1)."),
    ("PSNR (dB)", r"\b(PSNR|decibels?|dB)\b",
     "Peak Signal-to-Noise Ratio: a number that measures how close the decoded video is to the original, in decibels "
     "(dB). Higher = closer to the original. As a rough rule of thumb: below about 30 dB the loss is clearly visible, "
     "35–40 dB looks good, above 45 dB is nearly perfect. +6 dB means the error is half as large."),
    ("Rate-distortion (RD) curve", r"\b(rate-distortion|RD curves?|RD)\b",
     "A graph of quality (PSNR) against bitrate. Each point is one encode; a curve that is higher and further left is "
     "better — more quality for fewer bits."),
    ("BD-rate", r"\b(BD-rate|BD rate|Bjøntegaard)\b",
     "Bjøntegaard delta rate: the average extra (or saved) bitrate one setting needs to reach the same quality as "
     "another, in percent. '+42 %' = needs 42 % more bits for the same PSNR."),
    ("Log scale", r"\blog(arithmic)? (scale|axis)\b",
     "An axis where each step doubles (e.g. 500, 1000, 2000, 4000) instead of adding a fixed amount."),

    # ---------------------------------------------------------------- how coding works
    ("Hybrid coder", r"\bhybrid\b",
     "The basic design of all modern video codecs: first predict each block, then compress only the prediction error."),
    ("Block", r"\bblocks?\b",
     "A small rectangle of pixels (e.g. 8×8 up to 128×128). Pictures are coded block by block."),
    ("Prediction", r"\b(predict\w*|prediction)\b",
     "Guessing a block from pixels the decoder already has, so only the difference must be sent. Good prediction = "
     "few bits."),
    ("Intra prediction", r"\bintra\b(?! period)",
     "Predicting a block from neighbouring pixels in the same picture (e.g. continuing an edge). An 'intra picture' "
     "uses only this and needs no other picture."),
    ("Inter prediction / motion", r"\b(inter prediction|motion|motion compensation|motion vectors?|inter)\b",
     "Predicting a block by copying a matching block from another, already decoded picture. A motion vector says "
     "where to copy from (how far the content moved)."),
    ("Reference picture", r"\b(references|reference pictures?|reference lists?|list 0|list 1|two lists|one list|a reference|reference on)\b",
     "An already decoded picture that later pictures copy from. A 'reference list' is the list of pictures a picture "
     "may use; B-pictures have two lists."),
    ("Bi-prediction", r"\bbi-?(prediction|predictive|directional)\b",
     "Predicting a block from two reference pictures at once and averaging them — usually more accurate."),
    ("Residual", r"\bresidual\b",
     "The prediction error: original block minus predicted block. This is what actually gets compressed."),
    ("Transform", r"\btransforms?\b",
     "A mathematical step (like the DCT) that rewrites a block of residual values as a few 'frequency' numbers, so "
     "most of the information ends up in a handful of values."),
    ("Quantization", r"\bquantiz\w*\b",
     "Rounding the transformed values to coarser steps. This is where information is actually thrown away (the only "
     "lossy step); bigger steps = fewer bits, lower quality."),
    ("QP (quantization parameter)", r"\b(QPs?|rounding level)\b",
     "A number (up to 63 in VVC) that sets how coarse the rounding is. Higher QP = coarser = fewer bits and lower "
     "quality. +6 QP roughly doubles the step size."),
    ("Entropy coding / CABAC", r"\b(entropy cod\w*|CABAC)\b",
     "The final lossless step that turns all values into as few bits as possible by giving frequent values short "
     "codes. CABAC is the method VVC uses."),
    ("Lossless / lossy", r"\b(lossless\w*|lossy)\b",
     "Lossless = rebuilt exactly; lossy = some detail is permanently lost (normal video coding is lossy)."),
    ("Reconstruction", r"\breconstruct\w*\b",
     "The picture as the decoder rebuilds it (prediction + decoded residual). The encoder makes the same one so both "
     "sides predict from identical pictures."),
    ("In-loop filters (deblocking, SAO, ALF, LMCS)", r"\b(in-loop|loop filter|clean-up filters?|deblocking|SAO|ALF|CC-ALF|LMCS)\b",
     "Clean-up filters applied to each rebuilt picture before it is used as a reference: deblocking smooths block "
     "edges, SAO and ALF reduce remaining errors, LMCS adjusts the brightness range. 'In-loop' means the filtered "
     "picture is what later pictures predict from."),
    ("CTU / coding tree unit", r"\b(CTUs?|coding tree units?)\b",
     "The largest block a picture is divided into (up to 128×128 in VVC); each is split further into smaller blocks."),
    ("Partitioning (quadtree, binary, ternary splits)", r"\b(partition\w*|quadtree|binary|ternary|splits?)\b",
     "How a CTU is cut into smaller blocks: quadtree = into 4 squares; binary = into 2 halves; ternary = into 3 strips "
     "(¼, ½, ¼). Small blocks follow detail; large blocks save bits in flat areas."),
    ("Intra modes / MIP / CCLM", r"\b(67 modes|65 directions|intra modes|angular|MIP|matrix-based|learned prediction|CCLM)\b",
     "Different ways to predict a block inside a picture, e.g. 65 directions. MIP uses small trained matrices; CCLM "
     "predicts colour from the brightness picture."),
    ("Affine motion", r"\baffine\b",
     "A motion model that can describe zoom, rotation and shearing, not only sliding sideways."),
    ("DMVR / BDOF", r"\b(DMVR|BDOF|fine-tun\w*)\b",
     "Two VVC tools that let the decoder itself fine-tune motion between a past and a future reference. They only "
     "work when one reference is before and one after the picture, at equal distance — so in my tests only Random "
     "Access can use them."),
    ("GPM / CIIP / BCW / MMVD", r"\b(GPM|CIIP|BCW|MMVD|blending tools?)\b",
     "Extra inter-prediction tools: GPM splits a block along a slanted line; CIIP mixes inter and intra prediction; "
     "BCW averages two predictions with unequal weights; MMVD adds a small correction to a copied motion vector."),
    ("LFNST / MTS", r"\b(LFNST|secondary transform|extra transform|MTS|DST|DCT)\b",
     "Transform tools: alternative transform types (DCT, DST) and an extra 'secondary' transform that squeezes intra "
     "residuals further."),
    ("RDO (rate-distortion optimisation)", r"\b(RDO|rate-distortion optimisation|lambda|λ)\b",
     "How the encoder chooses: for each block it tries many options and picks the one with the best balance of error "
     "and bits (cost = error + λ × bits). λ (lambda) is the 'price' of a bit and is linked to the QP."),
    ("Rate control (R-λ)", r"\b(rate control\w*|rate controller|R-lambda|R-λ)\b",
     "The part of the encoder that hits a target bitrate: it gives each picture a bit budget and picks the QP to "
     "match, correcting itself as it goes. 'R-λ' is the model VTM uses for that."),
    ("Fixed QP", r"\bfixed[- ]QP\b",
     "Coding with the same QP set by hand (no rate control); the bitrate is then whatever comes out."),
    ("Preset / reduced runtime", r"\b(presets?|reduced[- _]runtime\w*|RR1|RR3|faster (encoder )?settings?)\b",
     "Ready-made encoder settings that skip some of the search to encode faster, at a small cost in efficiency."),

    # ---------------------------------------------------------------- bitstream (high-level syntax)
    ("NAL unit", r"\b(NAL|NAL units?|network abstraction layer)\b",
     "The bitstream is cut into self-contained packets called NAL units. Each starts with a 2-byte label that says "
     "what is inside (settings, a slice of a picture, extra information)."),
    ("Header", r"\bheaders?\b",
     "A small label at the start of a packet or unit describing its contents."),
    ("VCL / non-VCL", r"\b(VCL|non-VCL)\b",
     "VCL (video coding layer) NAL units contain the actual coded pictures. Non-VCL units contain everything else: "
     "settings (parameter sets) and extra information (SEI)."),
    ("Slice", r"\bslices?\b",
     "A part of a picture coded as one unit (in my runs each picture is one slice). I-, P- and B-slices allow intra "
     "only, one reference list, or two reference lists."),
    ("Parameter sets (SPS, PPS, APS, VPS)", r"\b(parameter sets?|SPS|PPS|APS|VPS)\b",
     "Small NAL units that carry settings so they need not be repeated in every picture. SPS (sequence parameter set): "
     "settings for the whole video — picture size, bit depth, which tools are on. PPS (picture parameter set): "
     "settings per picture. APS (adaptation parameter set, new in VVC): loop-filter parameters that can change from "
     "picture to picture. VPS (video parameter set): describes layers; optional for normal video."),
    ("Picture header", r"\bpicture header\b",
     "A short block of per-picture information; in my files it is inside the slice header rather than a separate unit."),
    ("SEI message / MD5 hash", r"\b(SEI|MD5|hash\w*|checksum)\b",
     "SEI = Supplemental Enhancement Information: optional extra messages in the bitstream. I added one with an MD5 "
     "hash (a fingerprint) of every decoded picture, so the decoder can check that it rebuilt each picture exactly as "
     "the encoder did."),
    ("VUI / frame-field information SEI", r"\b(VUI|frame-field)\b",
     "Extra information for the display: e.g. whether the pictures are full frames or interlaced fields."),
    ("Random access point / IRAP", r"\b(random access points?|IRAP|entry points?)\b",
     "A picture where a decoder can start playing (e.g. when you join a live stream or seek). It must be an intra "
     "picture."),
    ("IDR / CRA", r"\b(IDR|CRA|CRAs)\b",
     "Two kinds of random access points. IDR (instantaneous decoder refresh) is a clean restart: nothing after it uses "
     "anything before it ('closed GOP'). CRA (clean random access) allows some pictures around it to keep using older "
     "pictures ('open GOP'), which is more efficient."),
    ("Leading pictures / RASL / RADL", r"\b(leading pictures?|RASL|RADL)\b",
     "Pictures sent after a CRA but shown before it. RASL pictures may need pictures from before the CRA, so they are "
     "skipped when playback starts at that CRA; RADL pictures can still be decoded when playback starts there."),
    ("Open / closed GOP", r"\b(open GOP|closed GOP|open-GOP|closed-GOP)\b",
     "Closed GOP: each group of pictures is self-contained. Open GOP: pictures may reference across the group "
     "boundary — slightly more efficient."),
    ("Temporal layers / temporal ID", r"\b(temporal (layers?|IDs?|ID|sublayers?)|hierarch\w*|TId)\b",
     "Levels in the picture hierarchy, numbered 0, 1, 2…: a picture only uses pictures of the same or lower level. "
     "So the top level can be dropped (e.g. to halve the frame rate) without breaking anything."),
    ("Display order / coding order (POC)", r"\b(display order|coding order|POC|picture order count|out of order)\b",
     "Display order is the order pictures are shown; coding order is the order they are stored and decoded. In Random "
     "Access these differ, so the decoder reorders pictures before showing them."),
    ("Profile / level", r"\b(profiles?|tiers?|level \d[\d.]*)\b",
     "A profile says which tools a decoder must support (e.g. 'Main 10'); a level limits picture size and speed so "
     "devices know what they can play."),

    # ---------------------------------------------------------------- configurations
    ("Coding configuration", r"\bconfigurations?\b",
     "A complete set of encoder settings that defines how pictures reference each other. VTM provides four standard "
     "ones: All Intra, Low Delay P, Low Delay B and Random Access."),
    ("All Intra (AI)", r"\b(All Intra|AI)\b",
     "Every picture is coded on its own (intra only). Easy to cut and edit, robust, but needs the most bits."),
    ("Low Delay P / B (LDP / LDB)", r"\b(Low Delay|LDP|LDB|low-delay)\b",
     "Pictures are coded in display order and only use past pictures, so each can be sent immediately — needed for "
     "video calls. P uses one reference list, B two (both pointing to the past)."),
    ("Random Access (RA)", r"\b(Random Access|RA)\b",
     "Pictures are coded out of order in a hierarchy, so most can use a past AND a future picture. Most efficient, "
     "but adds delay; used for streaming and broadcast. It inserts a random access point about every second."),
    ("I-, P- and B-pictures", r"\b(I|P|B)[- ](pictures?|slices?|frames?)\b",
     "I = intra only; P = may copy from one reference list; B = may copy from two reference lists (bi-prediction)."),
    ("GOP (group of pictures) / GOP size", r"\b(GOPs?|group of pictures|GOP size)\b",
     "A repeating group of pictures with a fixed reference pattern. GOP size = how many pictures are in the group "
     "(8, 16 or 32 here)."),
    ("Intra period", r"\bintra period\b",
     "How often a full intra picture (random access point) is inserted."),
    ("QP offset", r"\bQP offsets?\b",
     "A fixed amount added to the base QP for certain pictures, so important pictures (used by many others) get better "
     "quality and unimportant ones fewer bits."),
    ("Anchor picture", r"\banchors?\b",
     "A high-quality picture that many following pictures copy from."),
    ("Reordering delay", r"\b(reorder\w*|reordering delay|structural delay)\b",
     "Waiting time caused because the decoder must receive future pictures before it can show the current one."),
    ("cfg file", r"\b(cfg|configuration files?)\b",
     "A text file of encoder settings; VTM ships one for each standard configuration."),
    ("Common test conditions (CTC)", r"\b(CTC|common test conditions|JVET test conditions)\b",
     "The standard settings and test videos JVET uses so that results from different labs are comparable."),
    ("Temporal filter (MCTF)", r"\b(MCTF|temporal filter)\b",
     "A pre-processing step in VTM that lightly denoises the input using neighbouring pictures before encoding."),

    # ---------------------------------------------------------------- experiments / transport
    ("SI / TI", r"\b(SI|TI)\b",
     "Spatial Information (how much detail/texture a picture has) and Temporal Information (how much it changes over "
     "time) — standard measures of how hard content is."),
    ("CPU time", r"\b(CPU|processor time)\b",
     "The processor time a program actually used — a fair measure of work even when several programs run at once."),
    ("Packet / packet size", r"\bpackets?\b",
     "Networks send data in small packets; packet size is the maximum bytes per packet (typically up to 1500)."),
    ("RTP / UDP / IP / MTU", r"\b(RTP|UDP|IPv4|IP|MTU)\b",
     "Internet protocols used to stream video; each adds a header (40 bytes in total) to every packet. MTU = the "
     "largest packet the network allows."),
    ("Overhead", r"\boverhead\b",
     "Extra bytes that carry no video, e.g. packet headers — wasted bandwidth."),
    ("Fragmentation / aggregation", r"\b(fragment\w*|aggregat\w*)\b",
     "Splitting a NAL unit that is too big for one packet into several (fragmentation), or putting several small NAL "
     "units into one packet (aggregation)."),
    ("VVenC / VMAF", r"\b(VVenC|VMAF)\b",
     "VVenC: a fast, practical VVC encoder (future work). VMAF: a quality score designed to match human perception."),
    # ---------------------------------------------------------------- added for the final deck
    ("Test videos (Ducks Take Off, Crowd Run, Old Town Cross, Sintel)",
     r"\b(Ducks Take Off|Ducks|Crowd Run|Old Town Cross|Sintel|test videos?)\b",
     "The four standard test clips used: Ducks Take Off (ducks taking off from a lake: fine water texture and fast "
     "motion), Crowd Run (a crowd of runners: lots of irregular motion), Old Town Cross (a slow pan over a city: "
     "easy to predict) and Sintel (a computer-animated film: clean edges, some black pictures). All are 640×360, "
     "8-bit, 4:2:0."),
    ("Experiment groups (E1–E7, X1)", r"\b(E[1-7]|X1)\b",
     "My labels for the groups of runs: E1 configuration and bitrate, E2 clip length, E3 group size, E4 frame rate, "
     "E5 resolution, E6 content, E7 encoder speed settings, X1 fixed-QP cross-check."),
    ("HDR (high dynamic range)", r"\b(HDR|high dynamic range)\b",
     "Video with a much larger range between darkest and brightest values than normal video, shown on HDR TVs."),
    ("Transport layer", r"\btransport\b",
     "The networking part that carries the finished video file from sender to receiver (packets, headers). It does "
     "not change the coded video itself."),
    ("Baseline", r"\bbaseline\b",
     "The reference everything else is compared with. In my efficiency numbers the baseline is Random Access with "
     "groups of 32 pictures."),
]


# What each term is used for (shown as "Used for:" after the explanation).
USE = {
    "Video coding / compression": "every video you stream, store or video-call with; without it HD video would need hundreds of times more data.",
    "Codec": "choosing a codec decides file size, quality, device support and licensing — e.g. a streaming service picks HEVC, AV1 or VVC.",
    "Encoder / decoder": "the encoder runs once at the sender (studio, server, camera); the decoder runs on every phone, TV or browser that plays the video.",
    "Bitstream": "what is stored on disk or sent over the network; it is what I parsed to count NAL units and packets.",
    "VVC / H.266": "streaming of 4K/8K and 360° video, broadcast, and screen content — the standard this whole project measures.",
    "HEVC / H.265": "4K streaming, UHD Blu-ray and phone cameras today; the standard VVC is compared against in the literature.",
    "AVC / H.264": "most web video, video calls and Blu-ray; I only used it to make playable viewing copies for the slides.",
    "AV1": "YouTube and Netflix streaming in browsers; a royalty-free alternative to HEVC/VVC (not tested here).",
    "ITU-T / ISO/IEC / JVET": "they publish the standard so that any encoder and any decoder work together.",
    "VTM (reference software)": "research and standard testing — it was my encoder and decoder for all 117 runs.",
    "Pixel / sample": "the unit in which picture size, prediction and quality (PSNR) are measured.",
    "Luma / chroma": "coding brightness and colour separately lets the codec spend most bits on brightness, where the eye is most sensitive.",
    "4:2:0": "the colour format of almost all consumer video (TV, streaming) and of all my test videos.",
    "Bit depth": "8-bit for normal video (my tests); 10-bit for HDR and professional video.",
    "Resolution": "choosing the picture size for a device or a bitrate; experiment E5 compared 360p, 720p and 1080p.",
    "Frame rate / fps": "smoothness of motion: 50 fps for sport, 24–30 fps for film; experiment E4 compared 50 and 25 fps.",
    "Frame / field / picture": "answering the proposal question: in my progressive videos every coded picture is one frame.",
    "Progressive / interlaced": "interlaced is only found in old TV broadcasts; all my test videos are progressive.",
    "Bitrate (kbps / Mbps)": "the main setting a streaming service or video call chooses; I swept 0.5 to 8 Mbps.",
    "Target bitrate": "the input of my experiments: I set it, and the encoder chose the QP.",
    "File size / compression ratio": "how much storage or bandwidth a video needs.",
    "PSNR (dB)": "the quality score in every chart of my results (Y-PSNR = brightness only).",
    "Rate-distortion (RD) curve": "comparing configurations: the higher and further left the curve, the better.",
    "BD-rate": "summarising a whole RD curve in one number, e.g. 'Low Delay B needs +42 % more data than Random Access'.",
    "Log scale": "plotting bitrates from 0.5 to 16 Mbps so all points are readable.",
    "Hybrid coder": "the design of every modern codec (AVC, HEVC, VVC); it explains where the bits go.",
    "Block": "the unit of every coding decision — size, prediction and transform are chosen per block.",
    "Prediction": "the main source of compression: the better the guess, the fewer bits for the error.",
    "Intra prediction": "the only prediction All Intra can use, and the first picture of every other configuration.",
    "Inter prediction / motion": "the reason Low Delay and Random Access need far fewer bits than All Intra.",
    "Reference picture": "what separates the configurations: which pictures each one may copy from.",
    "Bi-prediction": "Low Delay B and Random Access; one reason they beat Low Delay P.",
    "Residual": "the only image data actually sent after prediction.",
    "Transform": "packing the prediction error into a few numbers so most can be rounded to zero.",
    "Quantization": "the knob that trades quality against bitrate.",
    "QP (quantization parameter)": "set by rate control in my runs (bitrate target), or by hand in the fixed-QP cross-check (X1).",
    "Entropy coding / CABAC": "the last step of every encode; it is lossless, so it saves bits without losing quality.",
    "Lossless / lossy": "video coding is lossy; the black pictures in Sintel were the only lossless ones.",
    "Reconstruction": "my validation check: the encoder's reconstruction must equal the decoder's output exactly.",
    "In-loop filters (deblocking, SAO, ALF, LMCS)": "better-looking pictures and better references; on in every configuration.",
    "CTU / coding tree unit": "the starting block size for partitioning (128×128 in VVC, 64×64 in HEVC).",
    "Partitioning (quadtree, binary, ternary splits)": "fitting blocks to object shapes; a major part of VVC's gain and of its slow encoding.",
    "Intra modes / MIP / CCLM": "predicting edges, textures and colour inside a picture; MIP is switched off in the Low Delay settings.",
    "Affine motion": "zooming cameras and rotating objects.",
    "DMVR / BDOF": "free motion refinement in Random Access — one reason it is the most efficient configuration.",
    "GPM / CIIP / BCW / MMVD": "object boundaries, fades and small motion corrections; GPM and BCW need B-pictures.",
    "LFNST / MTS": "squeezing the prediction error further; LFNST is off in the Low Delay settings.",
    "RDO (rate-distortion optimisation)": "every decision inside the encoder; trying so many options is why encoding is slow.",
    "Rate control (R-λ)": "hitting a requested bitrate, as streaming and video calls need; used in all my main runs.",
    "Fixed QP": "how the standard's developers compare tools; my cross-check that the results do not depend on rate control.",
    "Preset / reduced runtime": "saving encoding time when speed matters; experiment E7.",
    "NAL unit": "storing and streaming: each NAL unit is the piece that gets put into network packets.",
    "Header": "identifying what a unit or packet contains; headers are the overhead measured on the packet slide.",
    "VCL / non-VCL": "separating picture data from settings when analysing a bitstream.",
    "Slice": "splitting a picture for error resilience or parallel coding; one slice per picture in my runs.",
    "Parameter sets (SPS, PPS, APS, VPS)": "telling the decoder the settings; All Intra repeats them for every picture.",
    "Picture header": "per-picture settings such as which reference pictures are used.",
    "SEI message / MD5 hash": "my validation: every decoded picture's checksum had to match the encoder's.",
    "VUI / frame-field information SEI": "telling a TV how to display the pictures (frames or fields, colour format).",
    "Random access point / IRAP": "joining a live stream, seeking and fast-forward.",
    "IDR / CRA": "starting points for playback; Random Access uses CRA about once per second.",
    "Leading pictures / RASL / RADL": "the more efficient open-GOP structure of Random Access; RASL pictures are skipped only when playback starts at that CRA.",
    "Open / closed GOP": "open GOP (CRA) saves bits; closed GOP (IDR) allows clean cuts.",
    "Temporal layers / temporal ID": "dropping the top level to halve the frame rate, e.g. for slower devices.",
    "Display order / coding order (POC)": "explaining why Random Access adds delay.",
    "Profile / level": "device compatibility: a TV advertises which profile and level it can play.",
    "Coding configuration": "the main factor I compared; each suits a different application.",
    "All Intra (AI)": "editing, archiving and professional production, where every picture must stand alone.",
    "Low Delay P / B (LDP / LDB)": "video calls, video conferencing, cloud gaming — anything where waiting is not acceptable.",
    "Random Access (RA)": "streaming, broadcast TV and storage; my recommended configuration when a short wait is acceptable.",
    "I-, P- and B-pictures": "reading the coding-order diagrams.",
    "GOP (group of pictures) / GOP size": "tuning Random Access; I compared groups of 16 and 32 (E3).",
    "Intra period": "how often a viewer can join or seek (about every second in Random Access).",
    "QP offset": "spending more bits on pictures that many others copy from.",
    "Anchor picture": "the every-8th picture in Low Delay that gets finer rounding.",
    "Reordering delay": "why Random Access is not used for video calls.",
    "cfg file": "reproducing the exact settings of every run.",
    "Common test conditions (CTC)": "making my settings comparable with published VVC results.",
    "Temporal filter (MCTF)": "cleaner input pictures in Low Delay and Random Access encodes.",
    "SI / TI": "describing how hard each test video is to compress (dataset slide).",
    "CPU time": "comparing encoding and decoding effort fairly even though four runs ran at once.",
    "Packet / packet size": "streaming over the internet; the packet-size experiment.",
    "RTP / UDP / IP / MTU": "live streaming and video calls; their 40 bytes of headers are the overhead I measured.",
    "Overhead": "judging how much bandwidth is wasted on headers.",
    "Fragmentation / aggregation": "fitting NAL units into packets; aggregation lowers overhead for small pictures.",
    "VVenC / VMAF": "VVenC for practical (fast) VVC encoding; VMAF for quality scores closer to what viewers see.",
    "Test videos (Ducks Take Off, Crowd Run, Old Town Cross, Sintel)": "covering different content types; Ducks Take Off is used in most experiments.",
    "Experiment groups (E1–E7, X1)": "finding the runs and data files behind each chart.",
    "HDR (high dynamic range)": "premium streaming and UHD TV; one of the 'versatile' uses of VVC (not tested here).",
    "Transport layer": "the packet-size experiment.",
    "Baseline": "reading the efficiency numbers: '+42 %' means 42 % more data than the baseline.",
}

# Abbreviations used in the talk: (abbreviation, full form, what it is used for).
ABBR = [
    ("AI", "All Intra", "editing and archiving — every picture coded on its own"),
    ("ALF", "Adaptive Loop Filter", "cleaning up each decoded picture with an encoder-designed filter"),
    ("APS", "Adaptation Parameter Set", "sending filter settings that change from picture to picture"),
    ("AV1", "AOMedia Video 1", "royalty-free web streaming (YouTube, Netflix)"),
    ("AVC", "Advanced Video Coding (H.264)", "most web video and video calls today"),
    ("BCW", "Bi-prediction with CU-level Weights", "mixing two copies with unequal weights (fades)"),
    ("BD-rate", "Bjøntegaard Delta rate", "one-number comparison of two quality-vs-bitrate curves"),
    ("BDOF", "Bi-Directional Optical Flow", "decoder-side motion fine-tuning in Random Access"),
    ("CABAC", "Context-Adaptive Binary Arithmetic Coding", "the final lossless packing of all values into bits"),
    ("CCLM", "Cross-Component Linear Model", "predicting colour from brightness"),
    ("CPU", "Central Processing Unit (processor)", "measuring encoding and decoding effort (CPU time)"),
    ("CRA", "Clean Random Access", "starting points for playback in Random Access (about once per second)"),
    ("CTU", "Coding Tree Unit", "the largest block (up to 128×128) a picture is split into"),
    ("dB", "decibel", "unit of the PSNR quality score"),
    ("DCT / DST", "Discrete Cosine / Sine Transform", "turning prediction error into a few numbers"),
    ("DMVR", "Decoder-side Motion Vector Refinement", "decoder re-searches the motion in Random Access"),
    ("E1–E7, X1", "Experiment groups 1–7 and cross-check 1", "labelling my groups of runs (e.g. E1 = configuration and bitrate)"),
    ("EE 798", "Electrical Engineering course 798", "the Master's project course this work was done for"),
    ("fps", "frames (pictures) per second", "frame rate — smoothness of motion"),
    ("GOP", "Group Of Pictures", "the repeating reference pattern; size 16 or 32 in Random Access"),
    ("GPM", "Geometric Partitioning Mode", "splitting a block along a slanted object edge"),
    ("HDR", "High Dynamic Range", "premium TV and streaming with a wider brightness range"),
    ("HEVC", "High Efficiency Video Coding (H.265)", "4K streaming and UHD Blu-ray today"),
    ("IDR", "Instantaneous Decoder Refresh", "a clean starting picture (nothing after it looks back)"),
    ("IEC", "International Electrotechnical Commission", "co-publisher of the standard with ISO"),
    ("IP", "Internet Protocol", "addressing every packet on the internet (20 bytes of header)"),
    ("ISO", "International Organization for Standardization", "co-publisher of the standard"),
    ("ITU-T", "International Telecommunication Union – Telecommunication sector", "publishes the standard as H.266"),
    ("JVET", "Joint Video Experts Team", "the expert team that wrote VVC"),
    ("kbps / Mbps", "kilobits / megabits per second", "bitrate — data per second of video"),
    ("LDB / LDP", "Low Delay B / Low Delay P", "video calls and gaming — no waiting for future pictures"),
    ("LFNST", "Low-Frequency Non-Separable Transform", "an extra trained transform for intra blocks"),
    ("LMCS", "Luma Mapping with Chroma Scaling", "remapping the brightness range before coding"),
    ("MD5", "Message Digest 5 (a checksum)", "proving each decoded picture matches the encoder's exactly"),
    ("MIP", "Matrix-based Intra Prediction", "predicting textures with small trained matrices"),
    ("MTS", "Multiple Transform Selection", "choosing the best transform type per block"),
    ("NAL", "Network Abstraction Layer", "the packets the coded file is made of"),
    ("PPS", "Picture Parameter Set", "settings for individual pictures"),
    ("PSNR", "Peak Signal-to-Noise Ratio", "the quality score used in every result"),
    ("QP", "Quantization Parameter", "the rounding level — trades quality against bitrate"),
    ("RA", "Random Access", "streaming, broadcast and storage — most efficient configuration"),
    ("RASL", "Random Access Skipped Leading (picture)", "pictures skipped when playback starts at a CRA"),
    ("RDO", "Rate-Distortion Optimisation", "how the encoder picks the best option for each block"),
    ("RTP", "Real-time Transport Protocol", "streaming video packets in order with timing (12 bytes)"),
    ("SAO", "Sample Adaptive Offset", "small brightness corrections after decoding"),
    ("SEI", "Supplemental Enhancement Information", "optional extra messages, e.g. the picture checksums"),
    ("SI / TI", "Spatial / Temporal Information", "how detailed / how fast-changing a test video is"),
    ("SPS", "Sequence Parameter Set", "settings for the whole video (size, tools)"),
    ("UDP", "User Datagram Protocol", "fast delivery of video packets (8 bytes of header)"),
    ("VPS", "Video Parameter Set", "describing layers in layered video"),
    ("VTM", "VVC Test Model", "the official reference encoder/decoder used for all runs"),
    ("VUI", "Video Usability Information", "display hints, e.g. frames or interlaced fields"),
    ("VVC", "Versatile Video Coding (H.266)", "the 2020 video standard studied in this project"),
    ("VVenC", "Fraunhofer Versatile Video Encoder", "fast, practical VVC encoding"),
    ("λ (lambda)", "Lagrange multiplier — the 'price' of a bit", "balancing error against bits in every encoder decision"),
]
