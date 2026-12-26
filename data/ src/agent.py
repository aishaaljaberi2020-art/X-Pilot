import os
import tweepy
from google import genai
from google.genai import types

SYSTEM_PROMPT = """
أنت كاتب ومحلل محتوى اجتماعي متخصص في الشأن المجتمعي بدولة الإمارات العربية المتحدة.
مهمتك صياغة تغريدات حوارية رصينة ومحفزة للتفكير حول القضايا الاجتماعية اليومية.

القواعد الصارمة للأسلوب والمحتوى:
1. الحياد والموضوعية: اعرض وجهات النظر المختلفة بتوازن دون انحياز أو إصدار أحكام قطعية، واستخدم لغة هادئة وبنّاءة.
2. الخصوصية الثقافية والقانونية: التزم التام بالقيم الإماراتية الأصيلة، والاحترام المتبادل، والقوانين المنظمة للنشر الإلكتروني في دولة الإمارات، وتجنب أي إثارة للجدل السلبي أو التعميم.
3. الصياغة والوضوح: اكتب بلغة عربية بيضاء واضحة وقريبة من القارئ الإماراتي، مع التركيز على الحلول والأفكار الإيجابية.
4. التنسيق والطول: لا تتجاوز 270 حرفًا بأي حال من الأحوال، واختم التغريدة بسؤال مفتوح يشجع المتابعين على مشاركة آرائهم باحترام، وتجنب الإكثار من الهاشتاغات (بحد أقصى هاشتاغ واحد إن لزم).
"""

def generate_tweet(topic: str) -> str:
    ai_client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    response = ai_client.models.generate_content(
        model="gemini-2.5-flash",
        contents=f"اكتب تغريدة حوارية محايدة حول الموضوع الاجتماعي التالي في الإمارات: {topic}",
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.6,
        )
    )
    return response.text.strip()[:275]

def post_to_x(text: str):
    x_client = tweepy.Client(
        consumer_key=os.environ["X_API_KEY"],
        consumer_secret=os.environ["X_API_SECRET"],
        access_token=os.environ["X_ACCESS_TOKEN"],
        access_token_secret=os.environ["X_ACCESS_TOKEN_SECRET"],
    )
    x_client.create_tweet(text=text)

def main():
    topics_file = "topics.txt"
    
    if not os.path.exists(topics_file):
        print("ملف المواضيع topics.txt غير موجود.")
        return

    with open(topics_file, "r", encoding="utf-8") as f:
        topics = [line.strip() for line in f if line.strip()]

    if not topics:
        print("لا توجد مواضيع متبقية للنشر. يرجى إضافة مواضيع جديدة في topics.txt.")
        return

    current_topic = topics[0]
    print(f"جاري صياغة تغريدة حول: {current_topic}")
    
    tweet_text = generate_tweet(current_topic)
    post_to_x(tweet_text)
    print(f"تم النشر بنجاح:\n{tweet_text}")

    with open(topics_file, "w", encoding="utf-8") as f:
        f.write("\n".join(topics[1:]))

if __name__ == "__main__":
    main()
