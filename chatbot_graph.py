from answer_search import AnswerSearcher
from question_classifier import QuestionClassifier
from question_parser import QuestionPaser


class ChatBotGraph:
    def __init__(self):
        self.classifier = QuestionClassifier()
        self.parser = QuestionPaser()
        self.searcher = AnswerSearcher()
        self.default_answer = "没能理解你的伤寒论问题，请尽量直接提问证候、方剂、病机、功效、煎服法、禁忌或出处。"
        self.exit_words = {"exit", "quit", "q", "退出", "结束"}

    def chat_main(self, sent):
        res_classify = self.classifier.classify(sent)
        if not res_classify:
            return self.default_answer
        res_sql = self.parser.parser_main(res_classify)
        final_answers = self.searcher.search_main(res_sql)
        if not final_answers:
            return self.default_answer
        return "\n".join(final_answers)


if __name__ == "__main__":
    handler = ChatBotGraph()
    while 1:
        question = input("咨询:")
        if question.strip().lower() in handler.exit_words:
            print("客服机器人: 已退出咨询。")
            break
        answer = handler.chat_main(question)
        print("客服机器人:", answer)
