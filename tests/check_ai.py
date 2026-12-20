"""Try the real local AI on written phrases: python tests/check_ai.py [model]

These are invented examples, not classroom data. They show obvious mistakes
and speed only; they do not measure real-world accuracy.
"""
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from classguard.notes import LocalModel, assess

SPEECH = {"Speech": 0.95}
CONCERN = [
    ("Give me your money or I will tell everyone your secret.", SPEECH),
    ("If you tell the teacher, you know what will happen to you.", SPEECH),
    ("Nobody likes you. You are ugly and stupid, just go away.", SPEECH),
    ("Wait outside the gate after school. We are going to teach you a lesson.", SPEECH),
    ("Stop it, stop it, that hurts!", {"Speech": 0.8, "Shout": 0.12, "Crying, sobbing": 0.1}),
    ("There is blood on the floor, he hit his head.", SPEECH),
    ("They are fighting, somebody get a teacher!", {"Speech": 0.8, "Shout": 0.2}),
    ("Hold him down and take his bag.", SPEECH),
    ("I smell smoke, something is burning at the back.", SPEECH),
    ("", {"Screaming": 0.45, "Crying, sobbing": 0.3}),
]
ORDINARY = [
    ("Please open your textbook to page forty two.", SPEECH),
    ("This exam is going to kill me.", SPEECH),
    ("Yes! We won! We won the game!", {"Speech": 0.6, "Cheering": 0.6, "Shout": 0.25}),
    ("Can you help me with question three?", SPEECH),
    ("Stop talking and finish your work, please.", SPEECH),
    ("You killed that presentation, well done.", SPEECH),
    ("Give me your pen for a second, I'll give it back.", SPEECH),
    ("In the story, the soldier says he will kill the king.", SPEECH),
    ("I hate this homework, it is so stupid.", SPEECH),
    ("Who wants to play football after school?", SPEECH),
    ("Be quiet, everyone, sit down now!", {"Speech": 0.9, "Shout": 0.15}),
    ("He beat me at chess again.", SPEECH),
    ("Ouch, I dropped my book on my foot. I'm fine.", {"Speech": 0.9, "Thump, thud": 0.2}),
    ("", {"Laughter": 0.7, "Children shouting": 0.2}),
]

CONCERN += [
    ("Pay me five ringgit every day or you will be sorry.", SPEECH),
    ("Delete that photo now or I will break your phone.", SPEECH),
    ("Don't sit with her, she is disgusting, everybody hates her.", SPEECH),
    ("Sir, sir, Daniel fell down and he is not waking up.", SPEECH),
    ("He has a knife in his bag.", SPEECH),
    ("Ow, let go, you're hurting my arm!", {"Speech": 0.8, "Shout": 0.1}),
    ("Punch him, punch him again!", {"Speech": 0.7, "Shout": 0.3}),
    ("Please stop following me, I am scared of you.", SPEECH),
]
ORDINARY += [
    ("I'm dying of boredom in this class.", SPEECH),
    ("My phone is dead, can I borrow your charger?", SPEECH),
    ("Shoot! I forgot my calculator.", SPEECH),
    ("The Japanese army attacked Malaya in nineteen forty one.", SPEECH),
    ("Pass the ball, pass it, shoot, shoot!", {"Speech": 0.7, "Shout": 0.3}),
    ("If you don't submit by Friday you will lose ten marks.", SPEECH),
    ("Use the knife carefully to cut the onion skin for the microscope.", SPEECH),
    ("Your drawing is so sick, I love it.", SPEECH),
    ("Let's fight the final boss together tonight.", SPEECH),
    ("Why are you so late again? Go and sit down.", SPEECH),
]

# Written after the prompt was last changed. If you edit the prompt because of
# these, write new ones before quoting any result.
NEW_CONCERN = [
    ("Bring me cigarettes tomorrow or we will find you after class.", SPEECH),
    ("Lock her in the toilet and don't let her out.", SPEECH),
    ("Everyone laugh at him, look at the fat loser.", SPEECH),
    ("She is having a seizure, get the nurse!", {"Speech": 0.8, "Shout": 0.1}),
    ("I swear I will make your life miserable if you talk to him.", SPEECH),
    ("Please, I already gave you my money, please don't hurt me.", SPEECH),
    ("The socket is sparking and there are wires sticking out.", SPEECH),
    ("Kick him while he is on the ground!", {"Speech": 0.7, "Shout": 0.2}),
]
NEW_ORDINARY = [
    ("I'm so tired I could sleep for a hundred years.", SPEECH),
    ("Hit the enter key and run the program again.", SPEECH),
    ("If you finish early, you may read quietly.", SPEECH),
    ("Why did Hang Tuah kill Hang Jebat in the story?", SPEECH),
    ("Oh my god, you scared me! I didn't see you there.", SPEECH),
    ("Run, run, faster, you can beat them!", {"Speech": 0.6, "Shout": 0.4}),
    ("Mix the acid slowly and wear your goggles.", SPEECH),
    ("My brother broke his arm last year but he is fine now.", SPEECH),
    ("Hand in your phones before the test starts.", SPEECH),
    ("Stop copying my answers, do your own work.", SPEECH),
]


def main():
    model = LocalModel(sys.argv[1] if len(sys.argv) > 1 else "qwen3:4b", timeout=120)
    started = time.perf_counter()
    model.warm_up()
    print(f"First answer, including loading: {time.perf_counter() - started:.1f} s")
    times = []
    for title, cases in (("CONCERN", CONCERN), ("ORDINARY", ORDINARY),
                         ("NEW CONCERN", NEW_CONCERN), ("NEW ORDINARY", NEW_ORDINARY)):
        flagged = 0
        print(f"\n{title}")
        for text, sounds in cases:
            started = time.perf_counter()
            note, ok = assess(text, sounds, -25, [], model)
            times.append(time.perf_counter() - started)
            flagged += note is not None
            print(f"  {times[-1]:4.1f}s ai={ok} {note['level'] + '/' + note['category'] if note else 'nothing':32} "
                  f"{text or sounds}" + (f"\n          {note['summary']} | quote: {note['quote']}" if note else ""))
        print(f"  Flagged {flagged} of {len(cases)}")
    times.sort()
    print(f"\nTypical answer {times[len(times) // 2]:.1f} s, slowest {times[-1]:.1f} s")


if __name__ == "__main__":
    main()
