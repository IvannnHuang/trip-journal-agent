## Edwin

**0:00**

Hi, I’m Edwin. With Zarif and Ivan, I built Trip Journal. We started with a question. After a trip, how often do we actually sit down and write about it?

**0:17**

We remember the highlights. The details are harder. Which stall sold those doughnuts? What did dinner cost? We built our app to find those answers in the notes we already have.

**0:34**

I’ve selected a sample file from Kyoto. It contains stops, notes, and photo details. I’ll import it now.

**0:44**

Here’s our trip. We spent three days in Kyoto, with fourteen stops and twenty-seven notes. I’ll open the first day so we can follow one memory through the app.

**1:00**

We arrived at Kyoto Station that morning. By lunchtime, we were at Nishiki Market. One note caught my eye. The tamagoyaki was sweet, still warm, and worth four out of five.

**1:17**

I’ll organize this day. Here’s where our language model gets involved. It runs locally on this laptop through Ollama. It reads each note and suggests what it describes and where it belongs.

**1:35**

For a meal, we want the dish and rating together. For a train ride, we care more about the route and travel time. We keep the original wording in both cases.

**1:52**

Here’s the market note again. Our model picked food, Nishiki Market, and four out of five. That matches what we wrote, so I’ll accept it. We can always undo that choice if we spot a mistake later on.

## Zarif

**2:13**

I’m Zarif. I’ll show how we turn these notes into a journal. First, here’s another market snack. We gave the baby octopus two out of five.

**2:28**

I can change the dish, rating, or stop here. The note says the octopus was too chewy. That explains the low score. I’ll keep the original suggestion pending.

**2:43**

Now I’ll open our journal and choose a concise tone. We can also pick casual or detailed. I want a short account of our first day.

**2:58**

Our app gathers the stops and notes for that date. The model uses those records to write a summary and a paragraph for each stop.

**3:12**

Here’s the first draft. We can see four sentences flagged for review. The yellow highlight means our app couldn’t verify a citation for that sentence.

**3:26**

I’ll open the note beside Kyoto Station. We wrote that the airport train took about seventy-five minutes. We also bought transit cards. Now we can compare the draft with our own words.

**3:43**

Under How this was made, we can see which records went into the draft. Our app loaded five stops. It then fetched the notes for each one. Those numbers identify the source records. We can trace a sentence back to the note that inspired it.

**4:08**

I’ll add a personal opening to the summary and keep the citations. The change saves automatically. Once I’m done, our app marks the paragraph as mine and keeps my edits when I regenerate.

## Ivan

**4:27**

I’m Ivan. I’ll show how we use our agent to answer questions. Imagine we’re splitting expenses after the trip. I remember dinner, but I’ve forgotten the bill.

**4:42**

I’ll ask how much we paid at the izakaya. We wrote about the food in one note and the bill in another. Our agent needs to find the right one.

**4:58**

The answer starts with the correct amount, six thousand eight hundred yen for two. Then it contradicts itself and says the information is missing. We can check that claim.

**5:14**

Our dinner note confirms the price. It also says we paid cash. A correct number can still come with a misleading explanation. We want to catch both kinds of mistakes early. This is why we put the source right beside the answer.

**5:38**

Here we can see the agent searched for izakaya. It found three notes. The answer cites note thirty-seven, which contains the bill.

**5:50**

Now I’ll start a fresh conversation. What was the name of our hotel? We know we stayed there. Did we actually write down the name?

**6:04**

Our note mentions leaving bags early and checking in at three. It never names the hotel. This time, the agent correctly tells us that detail is missing.

**6:19**

We built Trip Journal so we could keep the small details that make a trip ours. We can revisit a meal, check a price, or rewrite a memory in our own voice. Thanks for joining us in Kyoto.