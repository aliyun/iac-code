# 字段核对与 schema 查询

返回主入口：[轻量消息队列（原 MNS）SMQ](knowledge://clouds/aliyun/products/mns/mns.md)。本页整理核对 MNS 资源字段时的读取顺序、schema 查询工具选择与临时失败处理，供字段存疑、约束未覆盖或来源冲突时按需读取。

## 读取顺序

任务明确约束 → 主入口资源小节 → 同产品相关专题 → 官方 schema / 产品指南 → 通用 ROS 专题（写法未给出时）；按需只读相关专题，不为已覆盖字段重复展开。

## 工具选择

- 已核实结论直接采用，不为已覆盖字段重复查 schema；仅对“未确认/查官方 schema”项或未覆盖字段用云 API 元数据工具查资源 schema（如 `aliyun_api_doc` 传 `product="ros"`、`action="GetResourceType"`、`detail="full"`，以实际签名为准，不臆造工具名或参数）；纯文档检索不能替代 schema 核对。

## 失败与重试

- schema/元数据查询提示“暂时不可用”时，短候后原样重试一次；仍失败则如实报告临时失败，不据此认定 API 不受支持，改用主入口与专题已核实结论并注明未确认项；不反复重试、不把文档搜索当 schema。官方 URL 仅记录出处。
