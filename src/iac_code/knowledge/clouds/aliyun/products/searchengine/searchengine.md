# 开放搜索向量检索版/召回引擎版（SearchEngine）

阿里云 OpenSearch 托管在线检索服务：向量检索版支持倒排与向量混合搜索，适合图搜、音视频、推荐、问答；召回引擎版面向大规模文本召回，支持 SQL、实时更新与索引压缩降本（[产品简介](https://help.aliyun.com/zh/open-search/what-is-opensearch-1/)、[召回引擎版](https://help.aliyun.com/zh/open-search/retrieval-engine-edition/)）。实例部署在 VPC 内，应用经 `Endpoint` 访问；产品版本不是 ROS 创建属性，勿发明版本字段。

## 资源选型

两类资源输出均经 `Fn::GetAtt` 读取，不用 `Ref` 自身。

- 新建并由栈管理实例：`ALIYUN::SearchEngine::Instance`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)）。必填 `Properties`：`ChargeType`、`Password`、`QrsNum`、`QrsSpec`、`SearcherDocSize`、`SearcherNum`、`SearcherSpec`、`UserName`、`VpcId`、`VSwitchId`，其他部署模式的条件必选项查官方定义；`QrsNum`/`SearcherNum`/`SearcherDocSize` 为整数（参数 `Type: Number`），其余 String。交换机须属于 `VpcId` 指定 VPC，本资源不建网。输出只有 `InstanceId`、`Endpoint`。仅创建时读[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)（网络/口令/参数元数据/计费）。
- 只读查询已有实例、不接管生命周期：`DATASOURCE::SearchEngine::Instances`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)）。声明在 `Resources` 段（ROS 无独立 `DataSources` 段，[数据源资源](https://help.aliyun.com/zh/ros/user-guide/data-source-resources)），可挂 `Condition`。无必填属性；可选输入仅 `InstanceId`、`ResourceGroupId`、`RefreshOptions`，官方类型均 String（参数 `Type: String`）；`InstanceId` 是输入不是输出。只读返回 `InstanceIds`、`Instances` 两个列表，不返回 `Endpoint`，不能变配。仅按实例 ID 查询且未点名其他输入时，`Properties` 只写 `InstanceId`；调用方明确要求传 `RefreshOptions` 时仍须写入，不能因其有默认值或未要求更新重查而省略，未点名的过滤项不加。跨栈复用单个实例按[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)核对；同时限定目标 ID 与期望资源组时，唯一命中后仍须将同一详情项的 `ResourceGroupId` 与期望值全等比较：不一致即停止复用并核实归属，一致才继续其余适用性核对，不能凭 ID 命中推定归属。

本页类型名、输入/输出属性名、参数类型、绑定、条件、刷新触发与点名键规则已核实给全，写或改查询模板据此落笔回读即可：无报错不读排查页，不为复查已给字段开专题、调 `GetResourceType` 或全库搜索；缺项、截断、冲突或需本页未覆盖的完整枚举才按[资源资料核对](knowledge://clouds/aliyun/products/searchengine/verify-resource-evidence.md)复核并标「未核实」，不用其他产品同名字段补值。

## 是否声明数据源

| 场景 | 结论 |
| --- | --- |
| 同栈新建后引用 | 不声明数据源，直接 `Fn::GetAtt` 本栈实例输出。 |
| 跨栈复用或盘点已有实例 | 声明数据源；纯盘点只输出列表、不要求唯一，接入单个目标走下方分诊。 |
| 资源栈更新时是否重查 | `RefreshOptions` 只决定栈更新时是否重查，完整有效值为 `Never`、`Always`，默认 `Never` 不重查、输出沿用上次结果，不是故障。调用方要求完整枚举并按 ASCII 升序时，`AllowedValues` 顺序为 `Always`、`Never`；仅要求更新时重查才把属性设为 `Always`，未点名该属性则不添加。 |

## 参数绑定与条件化

参数条目名与属性键分开确定：只有调用方明确给出参数名才照用；只点名属性、入口参数或取值约束不等于指定参数名。未单独命名且约定“资源逻辑 ID + 属性原名”时，必须直接拼接并保留属性原名大小写，`Ref` 指向拼接后的参数，不能沿用裸属性名。实例 ID/资源组 ID 已由专用参数供给时，`Ref` 只指向该参数，不再为同一属性另设参数；不用交付开关、其他资源输入/输出、类型名或 `InstanceIds` 充当标量 ID，列表输出不当单个 ID 传下游。外部输入未要求默认值时，用无 `Default` 的 `Type: String` 参数显式供值。调用方限定只用点名键时，模板级与参数级 `Description` 等未点名可选键同样不加。“必填参数”不等于统一添加 `Required: true`：未点名此键时不写，以无 `Default` 的参数要求供值；资源属性的必填约束也不自动转成参数级 `Required`。条件化交付复用已给条件（没有才在 `Conditions` 定义），数据源与引用其结果的输出挂同一 `Condition`，否则未启用时取属性失败。输出取本类型返回属性，创建与只读属性不可互换。缺值校验、`Required` 辨析与参数名/属性键/`Ref` 分层回读见[查询模板报错排查](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。

## 查询异常分诊

按序排除，未排除前不动刷新策略；刷新不修复实例状态、空结果、绑定/取值错误或身份不唯一，不作通用兜底，是否写 `Always` 只按上表判断：

1. 条件/绑定/输出：先确认数据源与输出的 `Condition` 是否成立（未启用不等于实例不存在；未声明条件时跳过、不新增），再按上文选型与绑定规则核对 `Ref` 目标与传入值、`Fn::GetAtt` 逻辑 ID 与属性名；修复落在绑定、条件归属或属性名。仍定位不到再读「查询模板报错排查」（参数命名/下游引用逐项回读、创建与只读返回属性对照、「实例已变更但输出未变」）。
2. 空结果/基数/身份/资源组：空列表、命中零项或多项都停止接入，仅当恰好一项详情 `InstanceId` 与调用方目标 ID 全等才通过身份核对，不取首项、不凭 `Description`/`UserName` 猜，已按 ID 过滤不替代身份核对。修正输入后按[实例列表基数与目标身份核对](knowledge://clouds/aliyun/products/searchengine/instance-list-target-identity.md)重核，仍不唯一即停止；身份唯一后按上述[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)完成资源组（如有限定）及其余适用性核对，未通过则改走新建。

## 关键约束

- 计费与变配：创建 `ChargeType` 属性表列 `Postpay`（后付费/按量付费），完整集合见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)「计费方式」；既有实例改计费/创建属性不承诺原地生效，先按[配置迁移](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)核实替换/删除后果。
- 容量：已给定直接绑定回读；自定数值才读[容量归位与定稿](knowledge://clouds/aliyun/products/searchengine/create-capacity-finalization.md)。
- 过滤组合、排序与空结果语义官方未说明，不得臆断。
