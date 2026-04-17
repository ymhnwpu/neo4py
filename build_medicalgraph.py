import csv
import os

from py2neo import Graph


class MedicalGraph:
    NODE_SPECS = (
        ("证候", "证候", "zhenghou.txt"),
        ("病机", "病机", "bingji.txt"),
        ("方剂", "方剂", "fangji.txt"),
        ("功效", "功效", "gongxiao.txt"),
        ("煎服法", "煎服法", "jianfufa.txt"),
        ("禁忌", "禁忌", "jinji.txt"),
        ("条文出处", "出处", "chuchu.txt"),
    )

    RELATION_SPECS = (
        ("病机", "病机", "对应病机"),
        ("方剂", "方剂", "对应方剂"),
        ("功效", "功效", "具有功效"),
        ("煎服法", "煎服法", "煎服法"),
        ("禁忌", "禁忌", "禁忌"),
        ("条文出处", "出处", "出处"),
    )

    def __init__(self):
        self.cur_dir = os.path.dirname(os.path.abspath(__file__))
        self.data_path = os.path.join(self.cur_dir, "shanghanlun.csv")
        self.dict_dir = os.path.join(self.cur_dir, "dict")
        self.g = Graph("neo4j://127.0.0.1:7687", auth=("neo4j", "shanghanlun"))

    def clean_value(self, value):
        if value is None:
            return ""
        return value.strip()

    def read_rows(self):
        rows = []
        with open(self.data_path, encoding="utf-8-sig", newline="") as csv_file:
            reader = csv.DictReader(csv_file)
            for row in reader:
                clean_row = {key: self.clean_value(value) for key, value in row.items()}
                if clean_row.get("证候"):
                    rows.append(clean_row)
        return rows

    def collect_graph_data(self, rows):
        node_values = {label: [] for _, label, _ in self.NODE_SPECS}
        node_seen = {label: set() for _, label, _ in self.NODE_SPECS}
        relations = []

        for row in rows:
            zhenghou_name = row["证候"]
            self.append_unique(node_values["证候"], node_seen["证候"], zhenghou_name)

            for csv_field, label, _ in self.NODE_SPECS[1:]:
                node_name = row.get(csv_field, "")
                if node_name:
                    self.append_unique(node_values[label], node_seen[label], node_name)

            for csv_field, target_label, relation_name in self.RELATION_SPECS:
                target_name = row.get(csv_field, "")
                if not target_name:
                    continue
                relations.append(("证候", zhenghou_name, relation_name, target_label, target_name))

        return node_values, relations

    def append_unique(self, bucket, seen, value):
        if value and value not in seen:
            seen.add(value)
            bucket.append(value)

    def export_dicts(self, node_values):
        os.makedirs(self.dict_dir, exist_ok=True)
        filename_map = {label: filename for _, label, filename in self.NODE_SPECS}
        for label, values in node_values.items():
            file_path = os.path.join(self.dict_dir, filename_map[label])
            with open(file_path, "w", encoding="utf-8") as dict_file:
                dict_file.write("\n".join(values))

    def graph_exists(self):
        count = self.g.run("MATCH (n:`证候`) RETURN count(n) AS count").evaluate()
        return bool(count)

    def merge_node(self, label, name):
        query = "MERGE (n:`{0}` {{name: $name}})".format(label)
        self.g.run(query, name=name)

    def merge_relation(self, start_label, start_name, relation_name, end_label, end_name):
        query = (
            "MATCH (a:`{0}` {{name: $start_name}}), (b:`{1}` {{name: $end_name}}) "
            "CREATE (a)-[:`{2}`]->(b)"
        ).format(start_label, end_label, relation_name)
        self.g.run(query, start_name=start_name, end_name=end_name)

    def create_graph(self, node_values, relations):
        for label, values in node_values.items():
            for value in values:
                self.merge_node(label, value)
            print("{0}: {1}".format(label, len(values)))

        for start_label, start_name, relation_name, end_label, end_name in relations:
            self.merge_relation(start_label, start_name, relation_name, end_label, end_name)
        print("关系: {0}".format(len(relations)))

    def build_graph(self):
        rows = self.read_rows()
        node_values, relations = self.collect_graph_data(rows)
        self.export_dicts(node_values)
        if self.graph_exists():
            print("已存在图谱，跳过构建")
            return
        self.create_graph(node_values, relations)
        print("知识图谱构建完成")


if __name__ == "__main__":
    handler = MedicalGraph()
    handler.build_graph()
