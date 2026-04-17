class QuestionPaser:
    DIRECT_CONFIG = {
        "zhenghou_bingji": {"entity_type": "zhenghou", "target_label": "病机", "relation": "对应病机", "field_label": "病机"},
        "zhenghou_fangji": {"entity_type": "zhenghou", "target_label": "方剂", "relation": "对应方剂", "field_label": "方剂"},
        "zhenghou_gongxiao": {"entity_type": "zhenghou", "target_label": "功效", "relation": "具有功效", "field_label": "功效"},
        "zhenghou_jianfufa": {"entity_type": "zhenghou", "target_label": "煎服法", "relation": "煎服法", "field_label": "煎服法"},
        "zhenghou_jinji": {"entity_type": "zhenghou", "target_label": "禁忌", "relation": "禁忌", "field_label": "禁忌"},
        "zhenghou_chuchu": {"entity_type": "zhenghou", "target_label": "出处", "relation": "出处", "field_label": "出处"},
    }

    CHILD_CONFIG = {
        "bingji": {"label": "病机", "relation": "对应病机"},
        "fangji": {"label": "方剂", "relation": "对应方剂"},
        "gongxiao": {"label": "功效", "relation": "具有功效"},
        "jianfufa": {"label": "煎服法", "relation": "煎服法"},
        "jinji": {"label": "禁忌", "relation": "禁忌"},
        "chuchu": {"label": "出处", "relation": "出处"},
    }

    def build_entitydict(self, args):
        entity_dict = {}
        for arg, types in args.items():
            for item_type in types:
                entity_dict.setdefault(item_type, []).append(arg)
        return entity_dict

    def parser_main(self, res_classify):
        entity_dict = self.build_entitydict(res_classify["args"])
        question_types = res_classify["question_types"]
        sqls = []

        for question_type in question_types:
            if question_type in self.DIRECT_CONFIG:
                sqls.extend(self.build_direct_sql(question_type, entity_dict))
            elif question_type == "child_to_zhenghou":
                sqls.extend(self.build_child_sql(entity_dict))
            elif question_type == "zhenghou_overview":
                sqls.extend(self.build_overview_sql(entity_dict.get("zhenghou", [])))

        return sqls

    def build_direct_sql(self, question_type, entity_dict):
        config = self.DIRECT_CONFIG[question_type]
        entities = entity_dict.get(config["entity_type"], [])
        sqls = []
        query = (
            "MATCH (s:`证候` {{name: $name}})-[:`{0}`]->(t:`{1}`) "
            "RETURN s.name AS entity, t.name AS value"
        ).format(config["relation"], config["target_label"])
        for entity in entities:
            sqls.append(
                {
                    "question_type": question_type,
                    "answer_type": "direct",
                    "entity": entity,
                    "field_label": config["field_label"],
                    "sql": [{"query": query, "params": {"name": entity}}],
                }
            )
        return sqls

    def build_child_sql(self, entity_dict):
        sqls = []
        for entity_type, config in self.CHILD_CONFIG.items():
            entities = entity_dict.get(entity_type, [])
            if not entities:
                continue
            query = (
                "MATCH (s:`证候`)-[:`{0}`]->(t:`{1}` {{name: $name}}) "
                "RETURN t.name AS entity, s.name AS value"
            ).format(config["relation"], config["label"])
            for entity in entities:
                sqls.append(
                    {
                        "question_type": "child_to_zhenghou",
                        "answer_type": "reverse",
                        "entity": entity,
                        "field_label": config["label"],
                        "sql": [{"query": query, "params": {"name": entity}}],
                    }
                )
        return sqls

    def build_overview_sql(self, entities):
        query = (
            "MATCH (s:`证候` {name: $name}) "
            "OPTIONAL MATCH (s)-[:`对应病机`]->(bingji:`病机`) "
            "OPTIONAL MATCH (s)-[:`对应方剂`]->(fangji:`方剂`) "
            "OPTIONAL MATCH (s)-[:`具有功效`]->(gongxiao:`功效`) "
            "OPTIONAL MATCH (s)-[:`煎服法`]->(jianfufa:`煎服法`) "
            "OPTIONAL MATCH (s)-[:`禁忌`]->(jinji:`禁忌`) "
            "OPTIONAL MATCH (s)-[:`出处`]->(chuchu:`出处`) "
            "RETURN s.name AS subject, "
            "collect(DISTINCT bingji.name) AS bingji, "
            "collect(DISTINCT fangji.name) AS fangji, "
            "collect(DISTINCT gongxiao.name) AS gongxiao, "
            "collect(DISTINCT jianfufa.name) AS jianfufa, "
            "collect(DISTINCT jinji.name) AS jinji, "
            "collect(DISTINCT chuchu.name) AS chuchu"
        )
        sqls = []
        for entity in entities:
            sqls.append(
                {
                    "question_type": "zhenghou_overview",
                    "answer_type": "overview",
                    "entity": entity,
                    "sql": [{"query": query, "params": {"name": entity}}],
                }
            )
        return sqls


if __name__ == "__main__":
    handler = QuestionPaser()
