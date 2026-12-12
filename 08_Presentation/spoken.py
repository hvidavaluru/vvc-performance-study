"""The words to say on each main slide — written to be read aloud, in plain language.

spoken(D, F) returns {slide title: text}. It replaces the spoken part of script_text.script() (the background notes
and likely questions stay there). Every number is computed from the measured results; codec features are explained by
what they do, not just named.
"""
import csv
import os
import statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _bits(c, kbps):
    p = os.path.join(ROOT, "04_Experiments", c, f"ducks360p50_{c}_tbr{kbps}k_f500", "frames.csv")
    fr = list(csv.DictReader(open(p)))
    b = [int(x["bits"]) / 1000 for x in fr]
    i = [int(x["bits"]) / 1000 for x in fr if x["slice_type"] == "I"]
    return {"mean": st.mean(b), "imax": max(i), "min": min(b)}


def spoken(D, F):
    n = len(D.m)
    run = {(r["configuration"], r["target_bitrate"]): r for r in D.g("E1_config_bitrate") if r["preset"] == "CTC"}
    q = lambda c, t: run[(c, t)]["qp_mean"]  # noqa: E731
    pq = lambda c, t: run[(c, t)]["psnr_y"]  # noqa: E731
    na, nr = F.get("nal_AI", {}), F.get("nal_RA_GOP32", {})
    pf = F.get("e1_cpu_pf", {})
    fl, fr = F.get("fr_LDB", [(0, 0)]), F.get("fr_RA_GOP32", [(0, 0)])
    pk = F.get("pk", {})
    b1, b5 = _bits("AI", 1000), _bits("AI", 500)
    r5 = _bits("RA_GOP32", 500)
    e1 = [r for r in D.g("E1_config_bitrate") if r["preset"] == "CTC"]
    sei = max(r["actual_bitrate_kbps"] - r["video_payload_kbps"] for r in e1)
    slow = max(r["enc_cpu_s_per_frame"] for r in D.m if r["width"] == 640)
    x_ai = 1 + F.get("bd_AI", 0) / 100
    T = {}

    T["Performance Analysis of VVC / H.266"] = (
        "Good morning, everyone. My project is a performance study of VVC — Versatile Video Coding, also called H.266. "
        "It's the newest video compression standard, and I tested it with its official reference software, VTM. First "
        "I'll explain how the codec works — especially its four coding configurations, the different ways it can "
        "organise a video. Then I'll show what I measured, including the actual videos, and finish with which "
        "configuration I'd recommend for which use.")

    T["Project objective"] = (
        "The question behind the project is simple: how much do the encoder's settings, and the type of video, change "
        "how well it compresses? To find out, I changed one thing at a time and kept everything else the same. For every "
        "run I measured the bitrate, the file size, the quality, and how long encoding and decoding took. That's "
        f"{n} encodes in total, and I decoded and checked every single one of them separately.")

    T["Proposal goals and what was delivered"] = (
        "Very quickly: this table maps my proposal to what I delivered. Every goal is covered — the theory, setting up "
        "the codec, the content types and all the parameters I promised. The last one, which configuration to use for "
        "which application, I'll answer at the very end.")

    T["Key terms used in this talk"] = (
        "Before I start, a few words I'll use all the time. A codec is the method that compresses video — the encoder "
        "makes the small file, the decoder turns it back into pictures. Bitrate is how much data per second the video "
        "uses. PSNR is the quality score: it measures how close the decoded video is to the original, and higher is "
        "better. Intra means a picture predicts itself from its own pixels; inter means it copies from other pictures. "
        "QP is how coarsely detail is rounded off — a higher QP means fewer bits and lower quality. And a coding "
        "configuration is the rule for which pictures are allowed to copy from which. Any other technical word is "
        "explained at the bottom of the slide where it appears.")

    T["The hybrid video coder"] = (
        "Before getting into VVC, let me explain how basically every modern video codec works, because VVC follows the "
        "same recipe. The picture is cut into small blocks, and for each block the encoder first tries to guess what it "
        "looks like. It can guess from the pixels right next to it in the same picture — that's called intra "
        "prediction. Or it can find a similar block in a picture it has already sent and copy it — that's inter "
        "prediction, and the arrow that says where to copy from is called a motion vector. Then only the difference "
        "between the guess and the real block is sent. That difference is converted by a transform into a few important "
        "numbers, and those numbers are rounded off. The rounding, called quantization, is the only step where "
        "information is actually thrown away. How rough the rounding is, is set by a number called QP: a higher QP means "
        "rougher rounding, fewer bits and lower quality. Finally, everything is packed into bits as tightly as possible. "
        "And the encoder also decodes its own output, so it copies from exactly the same pictures the decoder will have — "
        "I checked a digital fingerprint of every decoded picture to prove that.")

    T["VVC / H.266 at a glance"] = (
        "So what is VVC? It was finished in July 2020 by the same international standards groups that made H.264 and "
        "HEVC, the standards most video uses today. The goal was "
        "the same quality as HEVC with about half the data. In the official tests, the authors report about 42 percent "
        "savings for 4K video in random access mode, and about 25 percent when every picture is coded on its own. It's "
        "called 'versatile' because it's designed for very different uses at once — from 8K television and HDR to video "
        "calls, screen sharing and 360-degree video. Those savings are from the published papers — my own experiments "
        "compare VVC's settings with each other.")

    T["What is new in VVC (1/2): inside a picture"] = (
        "So where do VVC's savings come from? Mostly from giving the encoder more choices. Let me show the most "
        "important ones. Top left: block shapes. HEVC could only cut a picture into squares, so a horizon needed many "
        "small squares. VVC can also use rectangles, up to 128 pixels wide, so the sky stays one big block and the "
        "split follows the horizon. Top right: inside a picture, a block is predicted by continuing the pixels around "
        "it in some direction — VVC offers 65 directions instead of 33, so almost any edge is matched. Bottom left: "
        "CCLM, cross-component linear model, predicts the colour of a block from its brightness, because colour edges "
        "usually follow brightness edges. And bottom right: MIP, matrix-based intra prediction, multiplies the edge "
        "pixels by a small trained matrix — a tiny neural network — to predict textures that a straight direction "
        "can't.")

    T["What is new in VVC (2/2): between pictures"] = (
        "The second group is about copying between pictures and coding what's left. Top left: affine motion. Normally "
        "a block is copied with one arrow, which can only shift it. With two or three corner arrows, VVC can also "
        "describe zoom and rotation. Top right: DMVR and BDOF — decoder-side motion vector refinement and "
        "bi-directional optical flow. When there is a picture before and a picture after, the decoder itself nudges "
        "the copy arrows until both copies match, so the copy improves without the encoder spending a single bit. "
        "Remember that this needs a picture after — that matters for the configurations. Bottom left: transforms. The "
        "prediction error is rewritten as a few big numbers; VVC can choose among several transform types and add a "
        "trained second transform, so even more numbers round to zero. And bottom right: after decoding, clean-up "
        "filters smooth the block edges, so the next pictures copy from a cleaner picture.")

    T["The bitstream: NAL units and parameter sets"] = (
        "Now, how is the compressed video actually stored? The file is a chain of small packets called NAL units. The "
        "top row is the real start of one of my files. Each unit begins with a two-byte label, shown below it, and the "
        "most important part of that label is the type: it tells the decoder what is inside. There are three kinds. "
        "The teal ones are settings. The SPS, the sequence parameter set, is the settings page for the whole video: "
        "picture size, bits per sample and which tools are on. The PPS holds settings shared by the pictures, and the "
        "APS, which is new in VVC, holds filter settings that change from picture to picture. The blue ones are the "
        "coded pictures — one per picture, and almost the entire file. And the orange ones carry a checksum I added for "
        "every picture, so the decoder can prove it rebuilt each picture exactly. The configuration changes how often "
        f"the settings are repeated: before every picture in All Intra, {na.get('SPS_NUT', 0)} times in 500 pictures; only once at "
        f"the start in Low Delay; and {nr.get('SPS_NUT', 0)} times in Random Access — once at every point where a viewer could start "
        "watching, because a player can only start where the settings are available.")

    T["Random access, leading pictures and temporal layers"] = (
        "That brings me to random access: where can a player start — say, when you join a live stream or skip ahead? Only "
        "at a full intra picture, which doesn't depend on anything earlier. VVC has two kinds. An IDR picture is a clean "
        "break — nothing after it ever looks back. A CRA picture is a bit more relaxed: a few pictures that come right "
        "after it in the file, but are shown just before it, are still allowed to look back. If you start playing at "
        "that CRA, those few pictures — called RASL pictures — are simply skipped. You can see this in the picture at "
        "the bottom: the player joins at the red CRA; the crossed-out RASL pictures are shown before it but copy from a "
        "picture the player never received, so they're skipped, and from the CRA on everything plays. That flexibility "
        "saves bits, which "
        "is why Random Access uses CRA. In my files: in All Intra every picture is a starting point; in Low Delay only "
        f"the very first one. In Random Access there's one every 64 pictures, so about every 1.3 seconds, with "
        f"{nr.get('RASL_NUT', 0)} skippable pictures in total. The temporal IDs, 0 to 5, are the levels of the picture "
        "hierarchy. Because no picture ever copies from a higher level, you can drop the top level and simply get half "
        "the frame rate.")

    T["What is a picture in VVC — a frame or fields?"] = (
        "This was a question about my proposal: in VVC, is a picture a frame, or a combination of fields? A bit of "
        "background: old TV sent every other line first and then the rest — each half is called a field, and that's "
        "interlaced video. Modern video is progressive: every picture is a complete frame. In VVC, a picture is simply whatever is coded as one unit. For "
        "normal progressive video — which is all of my test material — a picture is a full frame. For interlaced video, "
        "each field is coded as its own separate picture; the two fields are not combined. VVC has no special tools for "
        "interlace — it just carries a small label telling the display whether the pictures are frames or fields.")

    T["The four VTM coding configurations"] = (
        "Now the core of the analysis: the four coding configurations. A configuration decides which pictures each "
        "picture is allowed to copy from, and in what order the pictures are coded. All Intra codes every picture "
        "completely on its own — nothing is ever copied from another picture. Low Delay P and Low Delay B code the "
        "pictures in the order they're shown, and only copy from the past. So each picture can be sent the moment it's "
        "coded, which is exactly what a video call needs. P can copy from one list of past pictures; B has two lists and "
        "can blend two copies together. Random Access codes the pictures out of order, so most pictures can copy from "
        "both the past and the future. The price is a short delay "
        "while the player puts the pictures back in order — fine for streaming, but not for a phone call.")

    T["Prediction structures"] = (
        "This picture shows the four structures. Each arrow goes from a picture to the picture that copies from it. All "
        "Intra has no arrows, and in Low Delay every arrow comes from the past — P has one list of earlier pictures, B "
        "has two, shown in blue and orange. Random Access is the interesting one. The number in each circle is the order "
        "in which it's coded. The last picture of the group is coded second, before the ones in between, then the "
        "middle one, then the quarters, and so on. So by the time the encoder "
        "gets to a picture in the middle, it already has a picture on each side to copy from, and it can average the two, "
        "which gives a much better guess. The pictures near the top are copied by many others, so they're coded at higher "
        "quality, and the ones at the bottom, which nobody copies, get the fewest bits.")

    T["All Intra in detail"] = (
        "Now each configuration in more detail, starting with All Intra. Every picture is coded on its own, so every "
        "picture is also a starting point. The standard test settings code only every eighth picture in this mode; I "
        "changed that so all 500 were coded, for a fair comparison. In "
        f"the file I found one IDR picture followed by {na.get('CRA_NUT', 0)} CRA pictures. It's robust — a damaged picture never affects the next one — but since nothing can be copied, it "
        "needs by far the most bits."
        + (f" On the other hand, it was the fastest to encode per picture — about {pf['AI']:.0f} seconds, against about "
           f"{pf['RA_GOP32']:.0f} for Random Access — because it never has to search for motion." if pf else ""))

    T["Low Delay P and Low Delay B in detail"] = (
        "Low Delay P and B work in groups of eight pictures. Only the very first picture is a full intra picture; after "
        "that, every picture has a short list of four earlier pictures it's allowed to copy from — the one just before it "
        "and a few earlier anchor pictures — and each block picks whichever matches best: one of them in P, or two "
        "blended together in B. The table shows something interesting: every eighth "
        "picture gets a lower QP, so it's coded at clearly better quality than the others. That picture acts as a solid "
        "anchor that the next group copies from. In Low Delay B, the "
        "second list also contains only past pictures — so 'B' here means 'can blend two references', not 'can look into "
        "the future'. That's why DMVR and BDOF, the two decoder tools I mentioned, can't be used at all in Low Delay. B "
        "does get a few extra blending tools that P doesn't have — for example, splitting a block along a slanted line, "
        "or blending two copies with unequal weights — and that helps it a little.")

    T["Random Access in detail"] = (
        "Random Access arranges 32 pictures into a hierarchy with six levels. The table shows the QP offset for each "
        "level. The anchor at the top gets the best quality, and the lowest level — half of all the pictures, which "
        "nobody copies from — gets the roughest. So the bits go where they're reused the most. Because the pictures in the middle have a reference on both sides, all the two-sided tools, like DMVR and BDOF, "
        "are switched on here. The cost is delay: the player has to wait for future pictures before it can show the "
        "current one — up to a whole group, about 0.64 seconds. The diagram on the right is drawn from the encoder's own "
        "log of my run.")

    T["Which VVC tools are actually switched on?"] = (
        "One thing I didn't expect: not every configuration is allowed to use every tool. I read this from the encoder's "
        "own log. I've grouped the tools into four families. The learned prediction and the extra transform, which "
        "make better guesses inside a picture, are switched off in both Low Delay modes. The decoder fine-tuning of the "
        "motion only works in Random Access, because it needs a picture before and a picture after. The new blending "
        "tools need B pictures, so Low Delay P doesn't get them. And the clean-up filters are on everywhere. The point "
        "is: Random Access gets every tool, so part of its advantage in my results comes from the tools it's allowed to "
        "use, not only from the order of the pictures. The full list of tools is in the backup slides.")

    T["How the encoder decides: RDO and rate control"] = (
        "One more piece before the results: how does the encoder make all these choices? It has two jobs. The first, on "
        "the left, is choosing the best way to code each block. It simply tries many options — block sizes, directions, "
        "motion arrows — and for each one it measures how much error is left and how many bits it costs. It gives each "
        "try a score, error plus lambda times bits, and keeps the lowest. Lambda is just the price of a bit: when bits "
        "are expensive, it accepts a bit more error to save them. Trying so many options is why the reference encoder is "
        "so slow. The second job, on the right, is hitting the bitrate I asked for. That's rate control. I give it a "
        "target, say 2 megabits per second. It splits that budget over each group of pictures, each picture and each "
        "block, turns each budget into a price and then into a QP, and after every picture it checks how many bits it "
        "really used and corrects itself. As my advisor suggested, this is how I ran the main study: I set the bitrate, "
        "and the QP is whatever the encoder chose.")

    T["Experimental design: one factor at a time"] = (
        "Now the experiments. Each row of this table answers one question by changing one thing and keeping everything "
        "else the same. Most runs use one test video, Ducks Take Off — ducks taking off from a lake, with lots of water "
        "texture and motion. The first row is the main experiment: all five configurations at five target bitrates on "
        "the full ten seconds. The other rows change, one at a time, the clip length, the group size, the frame rate, "
        "the picture size, the video itself and the encoder speed. The last row is a cross-check where I fixed the "
        "rounding level instead of the bitrate. "
        f"All {n} runs passed every check: I decoded each file separately, compared every decoded picture's fingerprint "
        "with the encoder's, and measured the quality against the original with my own tool.")

    T["Dataset: four content types from Xiph.org"] = (
        "The test videos come from Xiph.org, a well-known free collection. [Click to play.] The main one is Ducks Take Off: water full of "
        "fine ripples and ducks flying off, which is hard to compress. I coded ten seconds of it — 500 pictures — instead "
        "of the usual one or two seconds. The others are Crowd Run, with a lot of fast movement; Old Town Cross, a slow "
        "pan over a city; and Sintel, a computer-animated film. I scaled everything to 640 by 360 pixels, because the "
        f"reference encoder is extremely slow — up to about {slow / 60:.0f} minutes for a single picture.")

    T["Rate-distortion: five configurations"] = (
        "This is the main result. Each dot is one complete ten-second encode. Left to right is the bitrate, and bottom to "
        "top is the quality, so higher and further left is better. The order is clear and the same everywhere: Random "
        "Access on top, then Low Delay B, then Low Delay P, and All Intra far below. To put a number on it: for the same "
        f"quality, Low Delay B needs {F.get('bd_LDB', 0):.0f} percent more data than Random Access, Low Delay P "
        f"{F.get('bd_LDP', 0):.0f} percent more, and All Intra {F.get('bd_AI', 0):.0f} percent more — about "
        f"{x_ai:.1f} times as much. The curves also bend upwards: at higher bitrates each doubling buys more quality. "
        "And the order is exactly what the structures predict: the more useful pictures you can copy from, the fewer "
        "bits you need.")

    T["Watch: same bitrate, different configurations"] = (
        "Here's what that looks like. [Click to play.] These are the actual decoded videos, all at the same one megabit "
        "per second, next to the original. Watch the water. All Intra is blocky and flickers. The reason is how the bits "
        f"are spent. Every configuration uses about {b1['mean']:.0f} kilobits per picture on average, but All Intra has "
        "to rebuild every picture from scratch with that. Low Delay B and Random Access spend a lot on the first full "
        "picture, and after that many pictures cost only a fraction of a kilobit, because they mostly copy from pictures "
        "that were already sent. Random Access looks best, because it can copy from the future as well.")

    T["Watch: All Intra vs Random Access at 0.5 Mbps"] = (
        "At half a megabit per second the difference is even clearer. [Click to play.] Both videos use the same amount of "
        f"data — about {b5['mean']:.0f} kilobits per picture. That means every picture is squeezed roughly 270 times. All "
        "Intra has to fit each picture into that on its own, so rate control is forced into very rough rounding — a QP of "
        f"about {q('AI', 5e5):.0f} — and almost all the detail disappears. What's left are big flat blocks, and because "
        "every picture is coded separately, they jump around from one picture to the next. Random Access spends up to "
        f"{r5['imax']:.0f} kilobits on its occasional full pictures, and as little as {r5['min'] * 1000:.0f} bits on "
        "pictures that are almost entirely copied, so it keeps the ripples. I double-checked this: both runs pass every "
        "test. All Intra is simply being asked to work far below the bitrate it needs.")

    T["Bitrate controls the QP"] = (
        "This slide shows the point my advisor made: you can't really separate bitrate and QP. On the left is the QP that "
        "rate control picked. As I give it more bits, it chooses finer rounding — for All Intra, from about "
        f"{q('AI', 5e5):.0f} at half a megabit down to {q('AI', 16e6):.0f} at sixteen. On the right "
        "is how accurately the target was hit. At low bitrates it looks a few percent off, but that's mostly the "
        f"fingerprint data I added for checking — about {sei:.0f} kilobits per second. Counting only the video itself, "
        f"every run was within {F.get('rc_pay_max', 0):.1f} percent of its target.")

    T["Watch: what the bitrate buys"] = (
        "Here only the bitrate changes; it's always Random Access. [Click to play.] At half a megabit the encoder had to "
        f"use a QP of {q('RA_GOP32', 5e5):.0f}, and the water is smoothed out. At two megabits, QP "
        f"{q('RA_GOP32', 2e6):.0f}, most of the texture is back. At eight megabits, QP {q('RA_GOP32', 8e6):.0f}, it's very "
        "close to the original. Each time the bitrate goes up four times, the QP drops by about nine or ten, which makes "
        "the rounding about three times finer. And you can see the diminishing returns: the jump from half a megabit to "
        "two is far more visible than the jump from two to eight.")

    T["Rate control vs fixed QP"] = (
        "Does it matter that I controlled the encoder by bitrate instead of fixing the QP? I also coded the same clip "
        "with fixed QPs from 22 to 42 — the solid lines — and compared them with my rate-controlled runs, the hollow "
        "points. For Low Delay B they land on the same curve. For Random Access, rate control loses a little, up to about "
        f"{abs(F.get('rcq_min', 0)):.1f} dB at the lowest bitrate. Either way Random Access stays clearly ahead, so my "
        "conclusions don't depend on how the encoder was controlled.")

    T["RA GOP16 vs GOP32"] = (
        "Next, the group size: 16 versus 32 pictures, with everything else the same. On this clip the longer group was "
        f"actually slightly worse at every bitrate — by {abs(F.get('gop_dpsnr_max', 0)):.2f} to "
        f"{abs(F.get('gop_dpsnr_min', 0)):.2f} dB — and it took {100 * (F.get('gop_cpu_ratio', 1) - 1):.0f} percent longer "
        "to encode. With moving water, a picture 32 frames away just doesn't look much like the current one any more, so "
        "the extra level doesn't help — though that's one clip, so I wouldn't generalise it.")

    T["Does clip length matter?"] = (
        "Why ten-second clips? The quality drops as more of the clip is coded — but when I compared each short encode "
        "with the same pictures inside the ten-second one, they agree within "
        f"{F.get('dur_prefix_maxdiff', 0):.2f} dB. So it isn't the length: the later part, where the ducks take off, is "
        f"simply harder. A clip of just over a second would have overstated the quality by up to "
        f"{F.get('dur_64_maxdiff', 0):.1f} dB — short test clips can mislead.")

    T["Resolution"] = (
        "Resolution: the same scene at 360p, 720p and 1080p, at the same bitrates. At higher resolution the same bits are "
        "spread over four or nine times as many pixels, so each pixel gets fewer bits and the score drops. Each version "
        "is compared with its own original, so this doesn't say which looks better on your screen. The encoding time "
        + (f"per picture grew only about {F['res_cpu_pf'][1080] / F['res_cpu_pf'][360]:.1f} times " if "res_cpu_pf" in F
           else "grew ")
        + "for nine times the pixels.")

    T["Frame rate: 50 vs 25 fps"] = (
        "Frame rate: the same five seconds at 50 and 25 pictures per second. At 25, each picture gets twice the bits, "
        "but the pictures are further apart in time, so copying works less well. At half a megabit those effects cancel "
        f"— almost no gain ({fl[0][1]:+.1f} and {fr[0][1]:+.1f} dB). At eight megabits it gains {fl[-1][1]:.1f} and "
        f"{fr[-1][1]:.1f} dB — but you lose smoothness, which this score doesn't count.")

    T["Content dependence"] = (
        "The type of content turns out to matter more than any setting. At two megabits per second, the four videos are "
        f"about {F.get('content_spread', 0):.0f} dB apart — far more than the difference between configurations. Fine, "
        "random texture and irregular movement, like the water and the crowd, are the hardest, because they're so hard "
        "to predict. A slow pan and clean animation are much easier; the encoder can predict them almost perfectly.")

    T["Encoding complexity and presets"] = (
        f"Encoding took between {F.get('encdec_min', 0):,.0f} and {F.get('encdec_max', 0):,.0f} times as much processor "
        "time as decoding — the encoder does all the searching, and the decoder just follows its decisions. On the right "
        "are the encoder's built-in faster presets: their curves lie almost on top of each other. The first saved "
        f"{F.get('save_RR1', 0):.0f} percent of the time for only {F.get('bd_RR1', 0):.1f} percent more data, the fastest "
        f"{F.get('save_RR3', 0):.0f} percent for {F.get('bd_RR3', 0):.1f} percent. Most of the search buys very little.")

    T["Packet size (transport layer)"] = (
        "The last experiment is about sending the video over a network. After encoding, I took my finished files and "
        "split them into packets, the way a video stream is actually sent over the internet. Each packet looks like the "
        "strip on the left: 40 bytes of headers — the addresses and the order — and then the video data. The question "
        "is how much of the transmitted data is wasted on those headers. The chart answers it for each configuration, "
        "with small 512-byte packets in grey and normal 1,500-byte packets in teal. With small packets the headers add "
        "11 to 13 percent on top of the video; with large packets only 4.5 to 7 percent. All Intra is highest because "
        "its pictures are big and each one gets split into many packets. The video itself is identical in every case — "
        "only the overhead changes. So the takeaway: use the largest packets the network allows; it more than halves "
        "the waste.")

    T["Recommendations: which configuration for which use"] = (
        "So, what would I recommend? There are three situations. For streaming, broadcast or storage, use Random Access. "
        "Pictures can copy from both the past and the future, the pictures that are copied most get the finest rounding, "
        f"and every tool is allowed. The only price is a short wait of about a third of a second, which nobody notices "
        f"when watching a stream — and in return it needed the least data: Low Delay B needed {F.get('bd_LDB', 0):.0f} "
        "percent more. For live video like calls or gaming, waiting isn't an option, so use Low Delay B: each picture "
        "only copies from the past and can be sent immediately. And pick B over P, because B can blend two copies and "
        "gets extra tools. Use All Intra only when every picture really has to stand on its own, like for editing, "
        "because it costs about three times the data. Underneath are a few settings that also matter: groups of 16 "
        "pictures are enough, the first faster encoder setting is almost free, and the bitrate should be chosen per "
        "video — the slow city pan at half a megabit scored higher than the ducks at eight.")

    T["Conclusions"] = (
        "To wrap up. The goal of this project was to measure how the four ways of running a VVC encoder — All Intra, "
        "the two Low Delay modes and Random Access — trade picture quality against file size, delay and encoding time, "
        f"using the official reference software, four test videos and {n} checked encodes. The "
        "picture on the left is the headline: for the same quality, Low Delay B needs "
        f"{F.get('bd_LDB', 0):.0f} percent more data than Random Access, Low Delay P {F.get('bd_LDP', 0):.0f} percent, "
        "and All Intra more than three times as much. So, four findings. First, Random Access is the best choice "
        "whenever a short wait is acceptable, because it can copy from both directions and use every tool. Second, the "
        "video itself matters more than any setting. Third, encoding is the bottleneck — hundreds to thousands of times "
        "slower than decoding — though the first faster setting saves a lot of that for almost nothing. And fourth, the "
        "results are robust: the ranking was the same whether I set a bitrate or fixed the rounding level, and groups "
        "of 16 pictures did as well as 32. Thank you — I'm happy to take any questions.")

    return T
