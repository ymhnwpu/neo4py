import csv
import os

try:
    import ahocorasick
except ImportError:
    ahocorasick = None


class QuestionClassifier:
    ENTITY_SPECS = (
        ("zhenghou", "dict/zhenghou.txt", "证候"),
        ("bingji", "dict/bingji.txt", "病机"),
        ("fangji", "dict/fangji.txt", "方剂"),
        ("gongxiao", "dict/gongxiao.txt", "功效"),
        ("jianfufa", "dict/jianfufa.txt", "煎服法"),
        ("jinji", "dict/jinji.txt", "禁忌"),
        ("chuchu", "dict/chuchu.txt", "条文出处"),
    )

    def __init__(self):
        self.cur_dir = os.path.dirname(os.path.abspath(__file__))
        self.csv_path = os.path.join(self.cur_dir, "shanghanlun.csv")
        self.entity_words = self.load_entity_words()
        self.region_words = set()
        for words in self.entity_words.values():
            self.region_words.update(words)
        self.region_tree = self.build_actree(list(self.region_words))
        self.wdtype_dict = self.build_wdtype_dict()
        self.direct_qwds = {
            "bingji": ["病机", "机理"],
            "fangji": ["方剂", "方子", "用方", "什么方", "哪方"],
            "gongxiao": ["功效", "作用"],
            "jianfufa": ["煎服法", "煎法", "服法", "煎服", "怎么煎", "怎么服", "如何煎", "如何服"],
            "jinji": ["禁忌", "忌什么", "注意", "慎用"],
            "chuchu": ["出处", "条文出处", "哪一条", "哪条", "第几条"],
        }
        self.reverse_qwds = ["对应什么证候", "什么证候", "适用什么证候", "对应证候", "适用于什么证候"]
        self.child_types = ("bingji", "fangji", "gongxiao", "jianfufa", "jinji", "chuchu")
        print("question classifier init finished ......")

    def load_entity_words(self):
        entity_words = {}
        csv_fallback = self.load_words_from_csv()
        for entity_type, relative_path, csv_column in self.ENTITY_SPECS:
            file_path = os.path.join(self.cur_dir, relative_path)
            words = []
            if os.path.exists(file_path):
                with open(file_path, encoding="utf-8") as entity_file:
                    words = [line.strip() for line in entity_file if line.strip()]
            if not words:
                words = csv_fallback.get(csv_column, [])
            entity_words[entity_type] = words
        return entity_words

    def load_words_from_csv(self):
        words_by_column = {}
        if not os.path.exists(self.csv_path):
            return words_by_column

        with open(self.csv_path, encoding="utf-8-sig", newline="") as csv_file:
            reader = csv.DictReader(csv_file)
            rows = list(reader)

        for _, _, column in self.ENTITY_SPECS:
            seen = set()
            words = []
            for row in rows:
                value = (row.get(column) or "").strip()
                if value and value not in seen:
                    seen.add(value)
                    words.append(value)
            words_by_column[column] = words
        return words_by_column

    def build_wdtype_dict(self):
        wd_dict = {}
        for wd in self.region_words:
            wd_dict[wd] = []
            for entity_type, words in self.entity_words.items():
                if wd in words:
                    wd_dict[wd].append(entity_type)
        return wd_dict

    def build_actree(self, wordlist):
        if ahocorasick is None:
            return wordlist
        actree = ahocorasick.Automaton()
        for index, word in enumerate(wordlist):
            actree.add_word(word, (index, word))
        actree.make_automaton()
        return actree

    def check_entities(self, question):
        region_wds = []
        if ahocorasick is None:
            for word in self.region_tree:
                if word in question:
                    region_wds.append(word)
        else:
            for item in self.region_tree.iter(question):
                region_wds.append(item[1][1])

        stop_wds = []
        for wd1 in region_wds:
            for wd2 in region_wds:
                if wd1 in wd2 and wd1 != wd2:
                    stop_wds.append(wd1)

        final_wds = [wd for wd in region_wds if wd not in stop_wds]
        return {wd: self.wdtype_dict.get(wd, []) for wd in final_wds}

    def check_words(self, words, sent):
        return any(word in sent for word in words)

    def classify(self, question):
        medical_dict = self.check_entities(question)
        if not medical_dict:
            return {}

        data = {"args": medical_dict}
        entity_types = []
        for item_types in medical_dict.values():
            entity_types.extend(item_types)

        question_types = []

        if "zhenghou" in entity_types:
            for child_type, keywords in self.direct_qwds.items():
                if self.check_words(keywords, question):
                    question_types.append("zhenghou_{0}".format(child_type))

        if not question_types and any(child_type in entity_types for child_type in self.child_types):
            if self.check_words(self.reverse_qwds, question) or "zhenghou" not in entity_types:
                question_types.append("child_to_zhenghou")

        if not question_types and "zhenghou" in entity_types:
            question_types.append("zhenghou_overview")

        data["question_types"] = question_types
        return data


if __name__ == "__main__":
    handler = QuestionClassifier()
    while 1:
        question = input("input an question:")
        data = handler.classify(question)
        print(data)
