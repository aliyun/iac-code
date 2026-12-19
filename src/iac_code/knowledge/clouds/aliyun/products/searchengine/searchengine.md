# 开放搜索向量检索版/召回引擎版（SearchEngine）

阿里云 OpenSearch 托管在线检索服务：向量检索版支持倒排与向量混合搜索，适合图搜、音视频、推荐、问答；召回引擎版面向大规模文本召回，支持 SQL、实时更新与索引压缩降本（[产品简介](https://help.aliyun.com/zh/open-search/what-is-opensearch-1/)、[召回引擎版](https://help.aliyun.com/zh/open-search/retrieval-engine-edition/)）。实例部署在 VPC 内，应用经 `Endpoint` 访问；产品版本不是 ROS 创建属性，勿发明版本字段。

## 资源选型

- 新建并由栈管理实例：`ALIYUN::SearchEngine::Instance`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)）。官方属性表共列这十项，全部必填且不可更新：`ChargeType`、`Password`、`QrsNum`、`QrsSpec`、`SearcherDocSize`、`SearcherNum`、`SearcherSpec`、`UserName`、`VpcId`、`VSwitchId`；调用方未点名其他部署模式时此清单即完整必填清单，其他模式的条件必选项按官方定义核对。`QrsNum`/`SearcherNum`/`SearcherDocSize` 为整数（参数 `Type: Number`，`QrsNum`/`SearcherNum` 的 schema 最小值为 1），其余 String。交换机须属于 `VpcId` 指定 VPC，本资源不建网。输出只有 `InstanceId`、`Endpoint`。计费前提：属性表仅列 `Postpay`（后付费/按量付费），接受按量付费或未提偏好即按此定稿；要求非按量付费（预付费/包年包月等）则该新建路径前提未满足，创建定稿前按[非按量付费新建闸门](knowledge://clouds/aliyun/products/searchengine/new-instance-billing-gate.md)暂停新建、核实产品侧受支持的购买方式，不臆造预付费取值。创建期口令、网络接入或计费写法问题才读[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)；创建请求已发出并失败按[实例创建失败分诊](knowledge://clouds/aliyun/products/searchengine/create-instance-failure-triage.md)处理。
- 只读查询已有实例、不接管生命周期：`DATASOURCE::SearchEngine::Instances`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)）。声明在 `Resources` 段（ROS 无 `DataSources` 段，[数据源资源](https://help.aliyun.com/zh/ros/user-guide/data-source-resources)），可挂 `Condition`。无必填属性；可选输入 `InstanceId`、`ResourceGroupId`、`RefreshOptions` 均为 String；`InstanceId` 是输入不是输出。返回 `InstanceIds`、`Instances` 列表，不返回 `Endpoint`，不能变配。详情 `CreateTime`/`UpdateTime` 为 ISO8601 UTC，时长与旧实例释放时点先换算到同一时区后按时间差判定，不用时间先后挑选目标，见[配置迁移](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。跨栈复用先按[实例列表基数与目标身份核对](knowledge://clouds/aliyun/products/searchengine/instance-list-target-identity.md)唯一定位，再按[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)核对资源组等条件；查询报错见[查询模板报错排查](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。

## 读取与查证顺序

- 标准新建只读本页即可定稿：十项必填属性原名、类型与输出属性名已对照官方属性表与 `GetResourceType` schema 核实、清单完整。「按资源定义补齐必填属性」这类措辞是要求按本清单落值，不算点名复核；只有调用方明确要求核对官方文档/schema 或指定资料来源时才复核。
- 已核实字段不为「是否还有别的必填项或可选项」重复查证，也不用其他产品同名字段或历史样例补值。两类资源输出均经 `Fn::GetAtt` 读取，不用 `Ref` 自身。
- 口令 `NoEcho`、网络接入、明确要求非按量付费、计费写法被拒、自行定容量、创建已失败或跨栈复用/查询报错时才读对应专题。
- 缺项、截断、冲突或需完整枚举/单位时按[资源资料核对](knowledge://clouds/aliyun/products/searchengine/verify-resource-evidence.md)查证：先选对来源，通道故障按该页分流一次判定，域名解析失败即本次离线，不换入口/工具遍历；已核实项照用，未核实项标记并暂停。

## 是否声明数据源

| 场景 | 结论 |
| --- | --- |
| 同栈新建后引用 | 不声明数据源，直接 `Fn::GetAtt` 本栈实例输出。 |
| 跨栈复用或盘点已有实例 | 声明数据源；纯盘点只输出列表、不要求唯一，接入单个目标先做身份与适用性核对。 |
| 资源栈更新时是否重查 | `RefreshOptions` 只决定栈更新时是否重查，有效值 `Never`、`Always`，默认 `Never` 不重查、输出沿用上次结果，不是故障。仅要求更新时重查才设为 `Always`；有默认值的输入在调用方要求时仍须显式写入。 |

## 参数绑定与条件化

参数条目名与属性键分开确定，点名属性或取值约束不等于指定参数名。逐资源核对调用方明确绑定、参数条目名、属性键、`Ref` 目标与下游引用；未明确绑定时按模板既有命名约定回读，不把资源类型名当资源声明键。业务属性不得误绑交付开关、其他资源输入/输出或类型名；数据源输入不能当创建属性，列表输出不当单个 ID 传下游。外部输入未要求默认值时，用无 `Default` 的参数显式供值；必填性由无 `Default` 保证，资源属性必填不转成参数级 `Required: true`。条件化交付复用已给条件，资源与引用其输出的输出项挂同一 `Condition`。输出取本类型返回属性，创建与只读属性不可互换。调用方点名的参数元数据（`NoEcho`、`AllowedValues`、`AssociationProperty` 等）逐项照写并回读，优先于专题默认建议；取值限制只写已核实值，仅在调用方点名限制时添加；属性表仅列单一取值（如 `ChargeType`）不构成加白名单的理由。缺值校验、元数据与绑定细节见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)和[查询模板报错排查](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。

## 查询异常分诊

按序排除，未排除前不动刷新策略；刷新不修复实例状态、空结果、绑定/取值错误或身份不唯一：

1. 条件/绑定/输出：先确认数据源与输出的 `Condition` 是否成立（未启用不等于实例不存在），再核对 `Ref` 目标、传入值、`Fn::GetAtt` 逻辑 ID 与属性名；仍定位不到读[查询模板报错排查](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。
2. 空结果/基数/身份/资源组：空列表、命中零项或多项都停止接入；仅恰好一项详情 `InstanceId` 与目标 ID 全等才通过。修正输入后按[实例列表基数与目标身份核对](knowledge://clouds/aliyun/products/searchengine/instance-list-target-identity.md)重核，仍不唯一即停止；再按[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)完成资源组（如有限定）及其余适用性核对，未通过改走新建。

## 关键约束

- 计费与变配：`Postpay` 写法被拒或调用方指定其他后付费写法时，按[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)「计费方式」核对 schema 同义写法，不逐值试错。既有实例改计费/创建属性不承诺原地生效，先按[配置迁移](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)核实替换/删除后果。
- 容量：调用方已给定取值或要求外部供值时直接绑定回读、不读专题；自行决定数值才读[容量归位与定稿](knowledge://clouds/aliyun/products/searchengine/create-capacity-finalization.md)，创建期定稿后不承诺原地调整。
- 过滤组合、排序与空结果语义官方未说明，不得臆断。
