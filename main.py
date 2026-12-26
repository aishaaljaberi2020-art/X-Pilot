import os
import requests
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
    ai_client = genai.Client(api_key=os.environ["Gapi"])
    response = ai_client.models.generate_content(
        model="gemini-2.5-flash",
        contents=f"اكتب تغريدة حوارية محايدة حول الموضوع الاجتماعي التالي في الإمارات: {topic}",
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.6,
        )
    )
    return response.text.strip()[:275]

def get_x_channel_id(headers: dict) -> str:
    query = """
    query GetChannels {
      account {
        organizations {
          channels {
            id
            service
          }
        }
      }
    }
    """
    res = requests.post("https://buffer.com", headers=headers, json={"query": query}, timeout=15)
    res.raise_for_status()
    data = res.json()
    
    orgs = data.get("data", {}).get("account", {}).get("organizations", [])
    for org in orgs:
        for ch in org.get("channels", []):
            if ch.get("service") in ("twitter", "x"):
                return ch["id"]
    raise RuntimeError("لم يتم العثور على قناة X مربوطة في حساب Buffer الخاص بك.")

def send_to_buffer(text: str):
    buffer_token = os.environ["BUFFER_API"]
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {buffer_token}",
    }

    channel_id = get_x_channel_id(headers)

    mutation = """
    mutation CreatePost($text: String!, $channelId: ChannelId!) {
      createPost(
        input: {
          text: $text
          channelId: $channelId
          schedulingType: automatic
          mode: addToQueue
        }
      ) {
        ... on PostActionSuccess {
          post {
            id
            text
          }
        }
        ... on MutationError {
          message
        }
      }
    }
    """

    response = requests.post(
        "https://buffer.com",
        headers=headers,
        json={
            "query": mutation,
            "variables": {"text": text, "channelId": channel_id},
        },
        timeout=15,
    )
    response.raise_for_status()
    result = response.json()

    if "errors" in result:
        raise RuntimeError(f"Buffer GraphQL Error: {result['errors']}")

    create_data = result.get("data", {}).get("createPost", {})
    if "message" in create_data:
        raise RuntimeError(f"Buffer Mutation Error: {create_data['message']}")

def main():
    topics_file = "topics.txt"
    if not os.path.exists(topics_file):
        print("ملف المواضيع topics.txt غير موجود.")
        return

    with open(topics_file, "r", encoding="utf-8") as f:
        topics = [line.strip() for line in f if line.strip()]

    if not topics:
        print("لا توجد مواضيع متبقية للنشر.")
        return

    current_topic = topics[0]
    print(f"جاري صياغة تغريدة حول: {current_topic}")

    tweet_text = generate_tweet(current_topic)
    send_to_buffer(tweet_text)
    print(f"تمت إضافة التغريدة إلى Buffer بنجاح:\n{tweet_text}")

    with open(topics_file, "w", encoding="utf-8") as f:
        f.write("\n".join(topics[1:]))

if __name__ == "__main__":
    main()
