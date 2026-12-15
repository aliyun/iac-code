# GPDB 字段核对与资料选择

本页用于字段级疑问、约束不完整或资料冲突时的查询决策，不复制通用模板交付清单。

## 查询顺序

1. **先查官方 ROS 资源 schema**：`ALIYUN::GPDB::Account` 与 `ALIYUN::GPDB::Database` 的必填字段、`AllowedPattern`、枚举、默认值和输出属性，以资源 schema 为准；可用 ROS `GetResourceType` 查询资源类型的详细信息。
2. **再查官方资源文档页**：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-account#concept-768399e>、<https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-database>，用于核对字段说明、输出列表和资源行为。
3. **最后查产品指南**：<https://help.aliyun.com/zh/analyticdb/>，用于理解产品能力、适用场景和操作边界，不用产品宣传内容覆盖字段级 schema。

## 摘录不完整或冲突时

- 摘录只给出部分取值时，称为常见示例，并链接官方完整定义；不得写成完整枚举或校验白名单。
- 字段级冲突以较新的官方资源 schema 为准；产品指南只用于产品能力与操作语境。
- 当前资料未覆盖的约束（例如 `DatabaseName` 命名规则、`Owner` 的账号类型限制、`Collate` / `Ctype` 可用值），应保留“未确认”状态并给出查询目标，不在正文推断。
- 不要把本目录未覆盖其他 GPDB 资源类型理解为该能力不存在；涉及实例、网络、权限等其他资源时，查询对应 schema。

## 官方来源

- `ALIYUN::GPDB::Account` 资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-account#concept-768399e>
- `ALIYUN::GPDB::Database` 资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-database>
- AnalyticDB 产品指南：<https://help.aliyun.com/zh/analyticdb/>
