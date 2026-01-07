from zhipuai import ZhipuAI

API_KEY = "1065ce52d2004103a4bbd09519d9ae42.R882zwWFKF8PMOiV"

def main():
    client = ZhipuAI(api_key=API_KEY)

    try:
        print("开始调用 ZhipuAI SDK...")

        resp = client.chat.completions.create(
            model="glm-4.5-flash",  # 或文档里推荐的模型名
            messages=[
                {"role": "system", "content": "你是一个有用的AI助手。"},
                {"role": "user", "content": "请用一句话简要介绍一下LR(1)语法分析。"}
            ],
            # 不要传 thinking 参数
            temperature=0.7,
        )

        print("原始返回对象：", resp)
        try:
            print("\n模型回复：")
            print(resp.choices[0].message.content)
        except Exception:
            pass

    except Exception as e:
        print("调用出错：", e)

if __name__ == "__main__":
    main()