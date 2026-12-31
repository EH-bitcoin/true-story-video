"""Draw one disposable rehearsal question. No inputs about a film, memory, ranking or network."""
from pathlib import Path
import secrets
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import Parser, run_report

# Append only. A reported seed replays the same question across languages in this version.
QUESTIONS = (
    ("edge", "What is happening at the edge that the center has made easy to miss?",
     "盯着画面边上看一遍。正中间那件事让你漏看了什么？"),
    ("after", "Imagine arriving just after the action. What trace would still tell it?",
     "假如迟到一步，只看见事情过后的样子，什么痕迹能让人看懂刚才发生了什么？"),
    ("denied", "What would the scene feel like from somewhere the answer cannot yet be seen?",
     "站到一个还看不见答案的位置。这场戏会怎么变？"),
    ("texture", "If you could touch one surface here, how would it affect the way the scene moves?",
     "这里哪一种东西最想伸手摸一下？能让它的质地决定镜头怎么动吗？"),
    ("sound", "Which change in distance could the ear discover before the eye?",
     "什么东西靠近了或走远了，耳朵能比眼睛早一点发现？"),
    ("hold", "If the frame held still, what would keep changing for the viewer?",
     "把镜头留在原地。时间一长，观众眼里什么东西会变？"),
    ("scale", "Where does a tiny change have an outsized consequence? Which scale would you visit first?",
     "哪一点极小的变化会引起极大的后果？先看哪一头更有趣？"),
    ("absent", "What could stay outside the frame and still shape everything in it?",
     "有什么可以始终留在画外，却影响画面里的每一样东西？"),
    ("tempo", "What in this material has its own pulse? Let it choose the cut for a moment.",
     "材料里有什么自带节奏？让它来决定在哪儿切一次，会怎样？"),
    ("return", "Which detail might read differently if you showed the very same image again?",
     "原封不动再看一次，哪处细节会变个意思？"),
    ("mistake", "What reasonable assumption might the next image let the viewer correct unaided?",
     "观众可能先猜错哪件事？下一幅画能让他自己改口吗？"),
    ("obstacle", "If you could see only what resists the action, could you still follow it?",
     "只看那件挡着事情往前走的东西，还能跟上故事吗？"),
    ("shape", "What shape could link two places without pretending they share a location?",
     "哪一种轮廓能把两处地方接在一起，又不让人误以为它们在同一个地方？"),
    ("time", "What has been waiting longest here? How would a viewer notice the elapsed time?",
     "这里什么东西等得最久？观众凭什么看得出时间过去了？"),
    ("authority", "Which physical detail could a viewer check without taking the narrator’s word for it?",
     "暂时不相信讲述者，观众能凭哪个具体细节亲自核对？"),
    ("last", "Imagine ending the passage one action earlier. What would the viewer still carry into the next scene?",
     "提前一个动作结束这段戏，观众会带着什么进入下一场？"),
)


# A second starting position is only useful when a favorite already exists.
REHEARSALS = (
    ("other_end", "Stage it at the receiving end of an action. Give what arrives a chance to change the frame.",
     "到动作的另一端去。谁或什么接住了它？让抵达的那一下改变构图。"),
    ("surface", "Choose a real surface in the scene. Let a change on it carry what happens somewhere else.",
     "选一块确实存在的表面。别处发生的变化，怎么在这块表面上显出来？"),
    ("sound", "Start with a sound or a deliberate silence. Picture what a viewer would wait to see next.",
     "从一声响动或一阵有意的安静开场，画出听到这里最想看见的东西。"),
    ("hinge", "Take a small detail across a cut into a different scale or space. Protect the true chronology.",
     "从不起眼的局部切到另一个尺度或空间。让那个细节把前后连起来，别改变事件先后。"),
    ("material", "Let a property of one material stage the action. Make any visual analogy legible as interpretation.",
     "借一种材料的物性把动作演出来。若是视觉比喻，让人能认出这是创作演绎。"),
    ("witness", "Start from a witness or reference that stays put. Let the event cross its field of view.",
     "找一个始终留在原地的见证者或参照物，让事情从它眼前经过。"),
    ("offscreen", "Stage the decisive action outside the frame. Show the honest consequence within it.",
     "把最显眼的动作留在画外。留在画内的东西怎样让人察觉它的影响？"),
)


def draw(args):
    seed = secrets.randbits(52) if args.seed is None else args.seed
    if not 0 <= seed < 2**52:
        raise ValueError("Use an integer seed in [0, 2^52).")
    key, en, zh = QUESTIONS[seed % len(QUESTIONS)]
    chinese = args.language == "zh"
    result = dict(seed=seed, experiment=key, question=zh if chinese else en,
                  optional=True, language=args.language)
    if args.alternate:
        shot, alt_en, alt_zh = REHEARSALS[seed % len(REHEARSALS)]
        framing = ("暂时收起首选镜头，保持同一段事实和声音。" + alt_zh +
                   "先把这段从头演到尾，再把首选拿回来比较。两者都可以放弃。"
                   if chinese else "Set the favorite shot aside. Keep the same facts and sound. " + alt_en +
                   " Play the rival through before comparing. You can discard either or both.")
        result.update(rehearsal_id=shot, rehearsal=framing)
    return result


if __name__ == "__main__":
    parser = Parser(description=__doc__)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--alternate", action="store_true", help="Offer a rehearsal when you already have a favorite.")
    parser.add_argument("--language", choices=("en", "zh"), default="en")
    sys.exit(run_report(draw, parser.parse_args()))
