# 开放搜索向量检索版/召回引擎版（SearchEngine）

阿里云 OpenSearch 托管在线检索服务：向量检索版支持倒排与向量混合搜索，适合图搜、音视频、推荐、问答；召回引擎版面向大规模文本召回，支持 SQL、实时更新与索引压缩降本（[产品简介](https://help.aliyun.com/zh/open-search/what-is-opensearch-1/)、[召回引擎版](https://help.aliyun.com/zh/open-search/retrieval-engine-edition/)）。实例部署在 VPC 内，应用经 `Endpoint` 访问；产品版本不是 ROS 创建属性，勿发明版本字段。

## 资源选型

- 新建并由栈管理实例：`ALIYUN::SearchEngine::Instance`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)）。官方属性表列这十项，均必填且不可更新：`ChargeType`、`Password`、`QrsNum`、`QrsSpec`、`SearcherDocSize`、`SearcherNum`、`SearcherSpec`、`UserName`、`VpcId`、`VSwitchId`；其他部署模式的条件必选项查官方定义。`QrsNum`/`SearcherNum`/`SearcherDocSize` 为整数（参数 `Type: Number`，`QrsNum`/`SearcherNum` 的 schema 最小值为 1），其余 String。交换机须属于 `VpcId` 指定 VPC，本资源不建网。输出只有 `InstanceId`、`Endpoint`。计费：属性表仅列 `Postpay`（按量付费），按量或未提偏好即定稿；要求非按量付费（预付费等）则前提未满足，按[非按量付费新建闸门](knowledge://clouds/aliyun/products/searchengine/new-instance-billing-gate.md)暂停新建，不臆造预付费取值。创建请求已发出并失败按[实例创建失败分诊](knowledge://clouds/aliyun/products/searchengine/create-instance-failure-triage.md)处理。
- 只读查询已有实例、不接管生命周期：`DATASOURCE::SearchEngine::Instances`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)）。声明在 `Resources` 段（ROS 无 `DataSources` 段，[数据源资源](https://help.aliyun.com/zh/ros/user-guide/data-source-resources)），可挂 `Condition`；输入写在 `Properties` 内、键名用官方属性名。无必填属性；可选输入 `InstanceId`、`ResourceGroupId`、`RefreshOptions` 均为 String；`InstanceId` 是输入不是输出。返回 `InstanceIds`（实例 ID 列表）、`Instances`（实例详情列表，含 `InDebt`、`Spec`、`Status` 等），不返回 `Endpoint`，不能变配。详情 `CreateTime`/`UpdateTime` 为 ISO8601 UTC，不按时间先后挑目标。以上输入、输出与声明结构已核实，离线照用，不必联网复核；接入、迁移或报错才按下方索引进专题。

## 决策顺序与定点查阅路径

按决策先后定点读，前序未过不进下一步。只写只读查询模板、不接入具体实例时，第 1–3 步用本页即可定稿，身份、复用、迁移、排查与新建专题都不必读。

1. **定资源选型**：新建并管理生命周期用 `ALIYUN::SearchEngine::Instance`，直接转第 6 步；只读查询已有实例用 `DATASOURCE::SearchEngine::Instances`，不声明创建资源，也不为已有实例误新建，继续第 2 步。
2. **只读查询模板定稿**：类型、输入、绑定、条件与输出按本页「资源选型」「是否声明数据源」「参数绑定与条件化」落值；输出经 `Fn::GetAtt` 取 `InstanceIds`/`Instances`，不用 `Ref` 自身。
3. **需重查先定刷新策略**：先按「是否声明数据源」定 `RefreshOptions`，再查询或更新栈；输入未变不靠反复更新栈重查；刷新不替代输入核实或身份消歧。取值依本类型官方文档，不套用其他产品数据源。
4. **接入或复用已有实例**（仅在把已确认的单个实例写入下游配置时进入；`Outputs` 只暴露列表属盘点，不进本步）：先按[身份核对](knowledge://clouds/aliyun/products/searchengine/instance-list-target-identity.md)唯一定位目标，再按[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)核对；未唯一或未通过不接入。查询报错按「查询异常分诊」。
5. **迁移完成后、切换前**：按[配置迁移「切换前决策顺序」](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)的直达索引逐步判定：选型→需重查先定刷新→身份唯一→可用性闸门→时长换算→旧实例释放，每步只读该索引所指小节。
6. **新建实例**：按「资源选型」十项必填属性补齐；创建期网络、口令、计费与容量细节见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)。
7. **缺项、截断或冲突**：按[资源资料核对](knowledge://clouds/aliyun/products/searchengine/verify-resource-evidence.md)查证；已核实字段不重复复核，未核实项不臆断。

## 是否声明数据源

| 场景 | 结论 |
| --- | --- |
| 同栈新建后引用 | 不声明数据源，直接 `Fn::GetAtt` 本栈实例输出。 |
| 跨栈复用或盘点已有实例 | 声明数据源；纯盘点只输出列表、不要求唯一，接入单个目标先做身份与适用性核对。 |
| 资源栈更新时是否重查 | `RefreshOptions` 只决定栈更新时是否重查：`Never`（默认）不重查、沿用上次结果，不是故障；`Always` 始终重查，仅要求更新时重查才设；调用方要求时有默认值也显式写入。 |

## 参数绑定与条件化

外部输入经无 `Default` 的参数 `Ref` 供值；调用方称其为「必填参数」时无 `Default` 即满足，不写 `Required: true`（`Required` 只是展示元数据、不影响缺值校验，资源属性必填也不转化为它，[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。参数类型按资源定义映射，未点名的元数据不默认添加。调用方点名的逻辑 ID、参数名、绑定与引用表达式逐字落值，无需跨产品检索命名或结构先例。数据源输入不当创建属性，列表输出不当单个 ID 传下游；创建与只读返回属性不可互换。条件化交付时，资源与引用其输出的输出项挂同一 `Condition`。仅逐项点名元数据字段与值（泛泛要求复核元数据不算点名）或创建期口令/网络/计费细则才读[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)「外部输入与参数元数据」，绑定报错才读[查询模板报错排查](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。

## 查询异常分诊

按序排除，未排除前不动刷新策略；刷新不修复实例状态、空结果、绑定/取值错误或身份不唯一：

1. 条件/绑定/输出：先确认数据源与输出的 `Condition` 是否成立（未启用不等于实例不存在），再核对 `Ref` 目标、传入值、`Fn::GetAtt` 逻辑 ID 与属性名；仍定位不到读[查询模板报错排查](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。
2. 空结果/基数/身份/资源组：空列表、命中零项或多项都停止接入，仅恰好一项详情 `InstanceId` 与目标 ID 全等才通过；修正输入后按上方索引第 4 步重核身份与复用适用性（含资源组），未通过改走新建。

## 关键约束

- 计费与变配：`Postpay` 写法被拒或指定其他后付费写法时，按[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)「计费方式」核对 schema 同义写法，不逐值试错；既有实例改计费/创建属性不承诺原地生效，先按[配置迁移](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)核实替换/删除后果。
- 容量：已给定取值或要求外部供值时直接绑定回读、不读专题；自行定数值才读[容量归位与定稿](knowledge://clouds/aliyun/products/searchengine/create-capacity-finalization.md)，创建期定稿后不承诺原地调整。
- 过滤组合、排序与空结果语义官方未说明，不得臆断。
