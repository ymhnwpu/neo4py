from py2neo import Graph


class AnswerSearcher:
    def __init__(self):
        self.g = Graph("neo4j://127.0.0.1:7687", auth=("neo4j", "shanghanlun"))
        self.num_limit = 20

    def search_main(self, sqls):
        final_answers = []
        for sql_info in sqls:
            answers = []
            for query_info in sql_info["sql"]:
                params = query_info.get("params", {})
                answers.extend(self.g.run(query_info["query"], **params).data())
            final_answer = self.answer_prettify(sql_info, answers)
            if final_answer:
                final_answers.append(final_answer)
        return final_answers

    def unique_keep_order(self, values):
        seen = set()
        ordered = []
        for value in values:
            if not value:
                continue
            if value not in seen:
                seen.add(value)
                ordered.append(value)
        return ordered

    def format_values(self, values):
        ordered = self.unique_keep_order(values)
        return "；".join(ordered[: self.num_limit]) if ordered else "未收录"

    def answer_prettify(self, sql_info, answers):
        if not answers:
            return ""

        answer_type = sql_info["answer_type"]
        if answer_type == "direct":
            values = [item.get("value") for item in answers]
            return "{0}对应的{1}：{2}".format(
                sql_info["entity"], sql_info["field_label"], self.format_values(values)
            )

        if answer_type == "reverse":
            values = [item.get("value") for item in answers]
            return "{0}对应的证候：{1}".format(sql_info["entity"], self.format_values(values))

        if answer_type == "overview":
            answer = answers[0]
            lines = [
                "{0}的伤寒论信息如下：".format(answer.get("subject", sql_info["entity"])),
                "病机：{0}".format(self.format_values(answer.get("bingji", []))),
                "方剂：{0}".format(self.format_values(answer.get("fangji", []))),
                "功效：{0}".format(self.format_values(answer.get("gongxiao", []))),
                "煎服法：{0}".format(self.format_values(answer.get("jianfufa", []))),
                "禁忌：{0}".format(self.format_values(answer.get("jinji", []))),
                "出处：{0}".format(self.format_values(answer.get("chuchu", []))),
            ]
            return "\n".join(lines)

        return ""


if __name__ == "__main__":
    searcher = AnswerSearcher()
