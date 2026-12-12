SCRIPT = {'': "Good morning, everyone. I'm Harshitha, and my project is a performance study of VVC, Versatile Video Coding. "
     "It's also called H.266, and it's the newest standard for compressing video. I tested it with VTM, which is the "
     "official software written by the people who made the standard. I'll start with how it works, then show you "
     "what I measured, and I'll end with what I'd actually recommend.",
 'Project objective': 'So, the question I wanted to answer was pretty simple. How much do the encoder settings, and '
                      'the kind of video you give it, change how well it compresses? To find out, I changed one '
                      'thing at a time and kept everything else fixed. For every run I measured the bitrate, the '
                      'file size, the quality and the time it took. Quality here is a score called PSNR, and higher '
                      'just means closer to the original. In the end that was 117 encodes, and I checked every '
                      'single one of them.',
 'Proposal goals and what was delivered': 'This table ties it back to my proposal. Every goal is covered, and the '
                                          "last one, which setting to use for which application, is where I'll "
                                          'finish today.',
 'The hybrid video coder': 'Before we get to VVC, let me explain how a video codec works in general, because they '
                           'all follow this same idea. The picture is cut into small blocks. For each block, the '
                           'encoder first makes a guess. It can guess from the pixels right next to it, which is '
                           'called intra prediction. Or it can copy a similar block from a picture it already sent, '
                           'which is called inter prediction. Then it only sends the difference between the guess '
                           'and the real thing. That difference gets transformed and then rounded off, and that '
                           'rounding is the only place where detail is actually lost. How rough the rounding is, is '
                           'set by a number called the QP. Higher QP, rougher rounding, smaller file, lower quality. '
                           'And one nice detail: the encoder has a decoder built in, so both sides always work from '
                           'exactly the same pictures.',
 'VVC / H.266 at a glance': 'VVC was finished in July 2020, by the same groups that made H.264 and HEVC, the '
                            'standards most video uses today. The goal was the same quality as HEVC with about half '
                            'the data, and the developers report around 42 percent savings for 4K streaming. Those '
                            "numbers are from their papers. My own tests compare VVC's settings with each other.",
 'What is new in VVC (1/2): inside a picture': "So where do VVC's savings come from? Better guesses. The encoder "
                                               'only sends the difference between its guess and the real picture, so '
                                               'a better guess means a smaller file. These four tools work inside '
                                               'one picture. Top left is how the picture is cut into blocks. Each '
                                               'block gets its own guess, and every block costs a few bits to '
                                               'describe. The older standard could only cut a block into four '
                                               'squares, so along a horizon it ended up with lots of tiny squares. '
                                               'VVC can also cut a block in half or into three strips. So the sky '
                                               'becomes one long rectangle and the horizon a thin strip. Fewer '
                                               'blocks, and each one holds just one kind of thing, so the guess fits '
                                               'better. Top right: guessing a block from its neighbours. The encoder '
                                               'takes the pixels just above and to the left of the block and '
                                               'stretches them across it in one direction, like continuing a pattern '
                                               'of stripes. If the real edge sits between two allowed directions, '
                                               'the guess drifts off and that error has to be sent. With 65 '
                                               'directions instead of 33, the gaps are half as big, so the guess '
                                               'lines up with almost any edge. Bottom left is colour. Think of a red '
                                               'ball on green grass: wherever the brightness changes, the colour '
                                               'changes too. Brightness is decoded first, so VVC looks at the pixels '
                                               'around the block, learns a simple rule linking brightness to colour, '
                                               'and uses it to predict the colour. The decoder works out the same '
                                               'rule, so it costs nothing to send. And bottom right. Stretching edge '
                                               'pixels only works for straight edges, not for smooth shading or '
                                               'textures. So VVC has a set of built-in recipes for mixing all the '
                                               'edge pixels together, learned by training on real video. The encoder '
                                               'tries them and just tells the decoder which recipe worked best.',
 'What is new in VVC (2/2): between pictures': "These four are about copying between pictures, and about what's left "
                                               'over. Top left is affine motion. Normally a block is copied with one '
                                               'arrow, so the whole block moves by the same amount. That works when '
                                               'something slides, but not when the camera zooms or an object turns. '
                                               'Then the encoder would need lots of small blocks, each with its own '
                                               'arrow. With affine, it sends just two or three arrows at the '
                                               'corners, and every small patch inside works out its own movement '
                                               'from them. So the block can stretch, zoom or rotate in one piece. '
                                               "Top right is the decoder helping out. When there's a picture before "
                                               'and a picture after, a block can be predicted by averaging a copy '
                                               "from each. The encoder's two arrows are never perfectly accurate, "
                                               'and more accuracy costs bits. So the decoder itself tries tiny '
                                               'shifts and keeps the spot where the two copies agree best, and it '
                                               'even fine-tunes small patches. The encoder does the same '
                                               'calculation, so nothing extra is sent. Better copies, for free, but '
                                               "only when there's a picture after, so only in Random Access. Bottom "
                                               'left is the transform. The leftover error gets rewritten as a mix of '
                                               'wave patterns, from smooth to fine. Most of it lands in a few smooth '
                                               'ones, the rest rounds to zero, and zeros are almost free. VVC has '
                                               'two new tools here. The first, MTS, chooses the main transform. '
                                               "Normally it's the usual cosine patterns, but when a block is guessed "
                                               'from its edge, the error tends to be small near that edge and bigger '
                                               'further away, so the encoder can switch to other patterns that fit '
                                               'that shape better. The second, LFNST, is an extra step on top: a '
                                               'small trained transform that takes just the few biggest numbers and '
                                               'squeezes them again, which helps with diagonal detail. So MTS picks '
                                               'the first transform, and LFNST adds a second one. Either way: more '
                                               'zeros, fewer bits. And bottom right, the clean-up filters. Rounding '
                                               'leaves steps between blocks and small ripples. The filters smooth '
                                               'those out, and one of them is even designed by the encoder for each '
                                               'picture. The key point is that later pictures copy from this '
                                               'cleaned-up picture, so the filters make every following guess '
                                               'better, not just the look.',
 'The bitstream: NAL units and parameter sets': 'So how is all this stored in a file? As a chain of small packets '
                                                'called NAL units. This top row is the actual start of one of my '
                                                "files. Each packet has a short label that says what's inside. The "
                                                'teal ones are settings, like the picture size and which tools are '
                                                "turned on. The blue ones are the actual pictures, and they're "
                                                'almost the whole file, about 98.6 percent. The orange ones are '
                                                'checksums I added, so the decoder can prove it rebuilt every '
                                                'picture perfectly. And you can see at the bottom that the settings '
                                                'get repeated 500 times in All Intra, but only once in Low Delay.',
 'Random access, leading pictures and temporal layers': 'Now, what happens when you join a live stream halfway '
                                                        'through? The player can only start at a picture that '
                                                        "doesn't depend on anything earlier. VVC has two kinds. An "
                                                        'IDR picture is a clean break. A CRA picture is a bit more '
                                                        'relaxed. Look at the bottom. The player starts at the red '
                                                        'CRA. The crossed-out ones just before it are shown earlier '
                                                        'but sent later, and they need a picture the player never '
                                                        "got, so they're simply skipped. After that, everything "
                                                        'plays normally. You lose a fraction of a second, but it '
                                                        "saves bits, and that's why Random Access uses it. In my "
                                                        "files there's a starting point about every 1.3 seconds.",
 'What is a picture in VVC ?': 'This one was a question from my proposal review. Is a picture in VVC a full frame, '
                               'or half of one? Old TV used to send every other line, and those halves are called '
                               'fields. In VVC, a picture is just whatever gets coded as one unit. For normal video, '
                               "which is everything I tested, that's a full frame. For old interlaced video, each "
                               'field becomes its own picture, and VVC just labels them so the TV can put them back '
                               'together.',
 'The four coding configurations': 'Okay, this is the heart of the project. A configuration decides which pictures '
                                   'each picture is allowed to copy from. All Intra copies nothing. Every picture '
                                   "stands alone, which is great for editing, but it's expensive. Low Delay P and B "
                                   "only copy from the past, so each picture can be sent right away. That's what you "
                                   'need for a video call. And Random Access codes the pictures out of order, so '
                                   'most of them can copy from both the past and the future. The catch is a short '
                                   'delay, which is fine for streaming but not for a phone call.',
 'Prediction structures': "Here's the same thing drawn out. Each arrow means 'copies from'. In Random Access, the "
                          'numbers are the coding order: the last picture first, then the middle, then the ones in '
                          'between. So a picture in the middle already has one on each side to copy from, and the '
                          'pictures near the top, which get copied most, get the best quality.',
 'All Intra in detail': 'Quickly through each one. All Intra codes every picture on its own, so you can start or cut '
                        'anywhere, and an error never spreads. It was the fastest to encode, because it never '
                        'searches for motion, but it needs by far the most data.',
 'Low Delay P and Low Delay B in detail': 'Low Delay works in groups of eight. Each picture gets a short list of '
                                          "earlier pictures it's allowed to copy from, and each block picks the best "
                                          'one. In P, a block copies from one picture. In B, it can take two and '
                                          'blend them, which gives a better guess. The table shows that every eighth '
                                          'picture gets better quality, so it can act as an anchor for the next '
                                          'group. And notice, B here only blends two past pictures. It never looks '
                                          'into the future.',
 'Random Access in detail': 'Random Access builds a hierarchy. The pictures at the top get the best quality, and the '
                            'bottom level, half of all the pictures and copied by nobody, gets the least. So the '
                            "bits go where they're reused most. The cost is waiting for future pictures, up to about "
                            'two thirds of a second.',
 'Which VVC tools are actually switched on?': 'This one surprised me. Not every configuration gets every tool. I '
                                              "read this straight from the encoder's log. Low Delay is missing the "
                                              'smarter prediction and the decoder fine-tuning, and Low Delay P also '
                                              'misses the blending tools. Random Access gets everything. So part of '
                                              "why Random Access wins isn't just the picture order, it's also the "
                                              "tools it's allowed to use.",
 'How the encoder decides, and how it hits a bitrate': "One last bit of background, and it's an important one: how "
                                                       "does the bitrate I ask for actually turn into the encoder's "
                                                       'choices? The encoder has two jobs, one on each side of this '
                                                       'slide. On the left is the first job: picking the best way to '
                                                       'code each block. For every block, the encoder tries lots of '
                                                       'options: different block sizes, different directions, '
                                                       'different copy arrows. For each option it asks two '
                                                       'questions. How much error is left? And how many bits will it '
                                                       'cost? Then it gives each option a score, the error plus the '
                                                       'bits times a price, and keeps the option with the lowest '
                                                       'score. That price is called lambda. If bits are expensive, '
                                                       'the encoder happily accepts a bit more error to save them. '
                                                       'Trying all these options is exactly why the reference '
                                                       'encoder is so slow. On the right is the second job: hitting '
                                                       'the bitrate I asked for. This is called rate control, and '
                                                       "it's a bit like managing a monthly budget. Say I ask for two "
                                                       'megabits per second. First, the encoder splits that money: '
                                                       'so much for each group of pictures, then for each picture, '
                                                       'and then for each block. The important pictures, the ones '
                                                       'that many others copy from, get a bigger share. Second, it '
                                                       'turns each budget into a price for a bit: a small budget '
                                                       "means bits are expensive, a big budget means they're cheap. "
                                                       'Third, from that price it picks the QP, the rounding level. '
                                                       'Expensive bits mean rougher rounding. Then it codes the '
                                                       'picture, counts how many bits it really used, and if it '
                                                       'overspent, it makes the next pictures a bit stricter, and if '
                                                       'it underspent, a bit looser. So I never set the QP myself in '
                                                       'the main study. I set the bitrate, as my advisor suggested, '
                                                       'and the encoder worked out the QP for every picture and '
                                                       'every block on its own.',
 'Experimental design: one factor at a time': 'So here are the experiments. Each row is one question, and each one '
                                              'changes only one thing. Most use a clip called Ducks Take Off, ducks '
                                              "taking off from a lake, with lots of rippling water that's really "
                                              'hard to compress. The first row is the main experiment, all '
                                              'configurations at five bitrates, and all 117 runs passed every check.',
 'Dataset: four content types from Xiph.org': 'These are my four test videos, from a free collection called Xiph. '
                                              '[click to play] Ducks is the main one. Then Crowd Run with lots of '
                                              'fast movement, Old Town, a slow pan over a city, and Sintel, an '
                                              'animated film. The table shows how much detail and motion each one '
                                              'has. Everything is 640 by 360, because the reference encoder is '
                                              'really slow.',
 'Rate-distortion: five configurations': 'And this is the main result. Left to right is the bitrate, bottom to top '
                                         'is the quality. So you want to be up and to the left. The order never '
                                         'changes. Random Access is on top, then Low Delay B, then Low Delay P, and '
                                         'All Intra way down at the bottom. To put numbers on it, for the same '
                                         'quality Low Delay B needs 42 percent more data than Random Access, Low '
                                         'Delay P needs 53 percent more, and All Intra needs over three times as '
                                         "much. Which is exactly what you'd expect. The more you can copy from, the "
                                         'less you have to send.',
 'Same bitrate, different configurations': "But numbers only tell you so much, so here's what it actually looks "
                                           'like. [click to play] These are all at the same bitrate. Keep an eye on '
                                           'the water. All Intra, top right, is blocky and flickers, because it has '
                                           'to rebuild every picture from scratch with the same small budget. The '
                                           'others spend most of their bits on a few key pictures and copy the rest '
                                           'almost for free. Random Access, bottom right, looks the best.',
 'All Intra vs Random Access at 0.5 Mbps': 'At half a megabit, the difference is even clearer. [click to play] Each '
                                           "picture here gets about 10 kilobits, so it's squeezed around 270 times. "
                                           "All Intra, on the left, just can't cope. The encoder has to round so "
                                           'roughly that the detail turns into flat blocks that jump around. Random '
                                           'Access keeps the ripples, because most of its pictures are almost free '
                                           'copies. And I did check, both runs are completely valid. All Intra '
                                           'simply needs way more bits than this.',
 'Bitrate controls the rounding (QP)': 'And here you can see rate control at work. On the left, as I give it more '
                                       'bits, the encoder chooses finer rounding: for All Intra the QP went from '
                                       'about 51 down to 27. In the middle, the quality goes up as a result. And on '
                                       'the right, it hit the targets well: counting just the video, every run was '
                                       'within 3.9 percent of what I asked for.',
 'What the bitrate buys': 'Here only the bitrate changes. [click to play] At half a megabit the water is smoothed '
                          "out. At two, most of the texture comes back. At eight, it's very close to the original. "
                          'And notice that the jump from half a megabit to two is much bigger than from two to '
                          'eight. After a point, extra bits buy you less and less.',
 'Target bitrate vs fixed rounding (QP)': "I also wanted to make sure that controlling by bitrate didn't skew my "
                                          "results. So I repeated it with the QP fixed, which is how the standard's "
                                          'developers usually test. The results land almost on the same curves, and '
                                          'Random Access is still clearly ahead. So the conclusions hold either way.',
 'Random Access: groups of 16 vs 32 pictures': "Next, does a bigger group help? Here it's 16 versus 32 pictures. The "
                                               'curves are basically on top of each other, and 32 was actually very '
                                               'slightly worse, and seven percent slower. My guess is that with '
                                               "moving water, a picture 32 frames away just doesn't look much like "
                                               'the current one.',
 'Does clip length matter?': 'This is why I used ten-second clips. The quality drops as you code more of the clip. '
                             "But that's not because of the length itself. The later part, where the ducks actually "
                             'take off, is just harder. A one-second test clip would have made the quality look up '
                             'to 1.5 dB better than it really is. So short test clips can be misleading.',
 'Resolution': 'With resolution, the same bitrate gets spread over four times and nine times as many pixels, so the '
               "score drops. Each one is compared with its own original, so this doesn't tell you which looks best "
               'on a screen. And interestingly, the encoding time only went up about 4.6 times for nine times the '
               'pixels.',
 'Frame rate: 50 vs 25 fps': 'Halving the frame rate gives each picture twice the bits. But the pictures are further '
                             "apart, so copying doesn't work as well. At low bitrates those two effects basically "
                             'cancel out, so you gain almost nothing. And you lose smoothness, which this score '
                             "doesn't even measure.",
 'Content dependence': 'And this was the biggest effect of everything I tested. At the same bitrate, the four videos '
                       "are up to 20 dB apart. That's much more than the difference between any of the settings. The "
                       'slow city pan and the animation are easy to predict. The water and the crowd are almost '
                       'random, so prediction keeps failing.',
 'Watch: four contents at the same bitrate': 'You can really see that here. [click to play] Same codec, same '
                                             'settings, same bitrate. The city and the animation look sharp. The '
                                             'ducks and the crowd look soft and smeared. So the right bitrate really '
                                             "depends on what you're encoding.",
 'Watch: Crowd Run — Low Delay B vs Random Access': "And here's the configuration comparison on a harder clip. "
                                                    '[click to play] Look at the faces of the runners at the front. '
                                                    'Random Access is a bit cleaner, but the gap is smaller than '
                                                    'with the ducks. When hundreds of people move in different '
                                                    "directions, looking both ways doesn't help as much.",
 'Encoding complexity and presets': 'Now the cost. Encoding took between 516 and about 4,600 times longer than '
                                    'decoding. The encoder does all the searching, and the decoder just follows its '
                                    "instructions. On the right are the encoder's faster settings. The first one "
                                    'saved 42 percent of the time and needed only 0.7 percent more data. So most of '
                                    "that slow searching doesn't actually buy you much.",
 'Packet size (transport layer)': 'Last experiment. To send video over the internet, the file gets cut into packets, '
                                  "and every packet carries 40 bytes of address information. That's pure overhead. "
                                  'With small packets, that overhead adds 11 to 13 percent. With normal-sized '
                                  "packets it's only 4.5 to 7 percent. The video itself doesn't change at all. So "
                                  'the advice is simple: use the biggest packets the network allows.',
 'Recommendations: which configuration for which use': 'So, what would I actually recommend? For streaming, TV or '
                                                       'storing video, use Random Access. It needs the least data, '
                                                       "and the short wait doesn't matter when you're watching "
                                                       'something. For video calls or gaming, use Low Delay B. '
                                                       "There's no waiting, and it does better than P because it can "
                                                       'blend two pictures. And only use All Intra when every '
                                                       'picture really has to stand on its own, like for editing, '
                                                       'because it costs about three times the data. A few smaller '
                                                       'tips are at the bottom. Groups of 16 are enough, the first '
                                                       'faster setting is basically free, and you should pick the '
                                                       'bitrate based on the video.',
 'Conclusions': "So, to wrap up. I measured how VVC's four configurations trade quality against file size, delay and "
                'encoding time, using 117 checked encodes. The main takeaways. Random Access is the most efficient '
                'whenever you can afford a short delay. The video itself matters more than any setting. Encoding is '
                'by far the slow part. And the results held up no matter how I controlled the encoder. Thank you so '
                "much for listening. I'm happy to take any questions."}
