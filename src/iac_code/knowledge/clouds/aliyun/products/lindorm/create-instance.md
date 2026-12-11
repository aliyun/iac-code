# 创建 Lindorm 实例：选型、容量与计费

必填属性与网络前提见[云原生多模数据库 Lindorm](knowledge://clouds/aliyun/products/lindorm/lindorm.md)的「关键约束」。

## 何时采用

需要新建数据库资源时使用 `ALIYUN::Lindorm::Instance`；只是复用或核对已有实例则改用数据源，见[查询 Lindorm 实例](knowledge://clouds/aliyun/products/lindorm/query-instances.md)。属性与输出的完整定义、条件必填与枚举见[实例资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-lindorm-instance#concept-022e1f1)；本页只列影响选型、配置与排查的约束。

## 存储选型

`DiskCategory` 的 schema AllowedValues 为 `capacity_cloud_storage`、`cloud_efficiency`、`cloud_ssd`、`local_hdd_pro`、`local_ssd_pro`；官方描述确认 `cloud_efficiency` 为标准型存储，其余取值含义见官方文档。

- **云盘类存储**：用 `InstanceStorage` 指定存储容量（单位 GB）；合法容量范围以官方 schema 为准，配置前核对。
- **本地盘类存储**（`local_ssd_pro` / `local_hdd_pro`）：节点规格由 `CoreSpec` 指定；条件必填性与完整规格约束以官方 schema 为准，采用本地盘前核对。
- **冷存储**：`ColdStorage` 指定即开启，schema Range 800–1000000；不指定则不开启，不要为“默认值”主动填写。

## 引擎与节点

每个引擎独立提供“节点数量 + 节点规格”两类属性，按业务需要的数据模型选配，仅在业务需要或条件必填时填写：

- 宽表 LindormTable：`LindormNum`（schema Range 0–400）配套 `LindormSpec`。官方描述单可用区实例为 0–90，与 schema 上限 400 不同；多可用区分档以官方文档为准，不要把 schema 范围当作所有部署模式的合法区间。
- 时序 LindormTSDB：`TsdbNum`（schema Range 0–32）配套 `TsdbSpec`。官方描述称有效取值依赖计费方式，具体分档以官方 schema 为准。
- 搜索 LindormSearch：`SolrNum`（schema Range 0–60）配套 `SolrSpec`。
- 流 LindormStream：`StreamNum`（schema Range 0–90）配套 `StreamSpec`。
- 文件 LindormDFS：`FilestoreNum`（schema Range 0–60）配套 `FilestoreSpec`。官方描述称有效取值依赖计费方式，具体分档以官方 schema 为准。
- 规格取值的常见示例：`lindorm.g.xlarge`（宽表 `LindormSpec` 描述给出每节点 4 独享 CPU 核、16 GB 内存，时序/搜索/流规格描述亦列出该取值）；`FilestoreSpec` 的官方描述给出 `lindorm.c.xlarge`。这些只是常见示例，不是完整枚举或校验白名单，完整取值查官方 schema。

## 计费决策

- `InstanceChargeType`：`PREPAY`（包年包月）/ `POSTPAY`（按量付费），默认 `POSTPAY`。schema 还接受 `PrePaid`、`PostPaid`、`PayAsYouGo`、`Subscription` 等大小写与别名变体，完整列表见官方 schema，编写时建议统一用语义值。
- 包年包月配套：`PeriodUnit` 取 `Month` / `Year`（schema 含小写变体），`Period` 的 AllowedValues 为 1–9、12、24、36；`Period` 合法取值依赖 `PeriodUnit`，订阅计费下两者的必填性与合法组合以官方 schema 为准。

## 其他能力

- `DeletionProtection`：释放保护，默认 `false`；生产实例建议评估显式开启以防误删。
- `SecurityIpList`：IP 白名单（列表）；列表项结构以官方 schema 为准，配置前核对。
- `ResourceGroupId`：实例所属资源组，按需指定。

## 输出与后续

- 创建成功后经 `Fn::GetAtt` 取 `InstanceId`（实例 ID）、`AuthInfos`（认证信息）、`JdbcUrlList`（JDBC 连接地址列表）；后两者的内部结构以官方资源文档为准，接入应用前核对。
- 同栈创建后回查该实例：把输出 `InstanceId` 传入数据源的 `InstanceIds` 过滤条件即建立依赖，接法见[查询 Lindorm 实例](knowledge://clouds/aliyun/products/lindorm/query-instances.md)。

## 易错边界

- 官方描述里出现的 `PayType` 是 API 措辞，未出现在本资源属性列表中，ROS 计费属性名是 `InstanceChargeType`。
- 本地盘类型漏配 `CoreSpec`、包年包月漏配 `Period`/`PeriodUnit`：都是条件配套项，落值前按官方 schema 核对。
- 节点数范围随可用区形态与计费方式变化，schema Range 与官方描述不一致时到官方文档确认，不要当作唯一约束。
- 必填项缺失或 `DiskCategory` 取值不在枚举内会直接导致模板校验失败。
- 输出只有 `InstanceId`、`AuthInfos`、`JdbcUrlList` 三项；`Fn::GetAtt` 不得引用未列出的输出名。
