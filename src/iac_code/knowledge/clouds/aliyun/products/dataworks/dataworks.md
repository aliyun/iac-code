# 大数据开发治理平台 DataWorks 产品入口

DataWorks 是阿里云一站式智能大数据开发治理平台，覆盖数据集成、大数据与 AI 一体化开发、数据分析和主动数据资产治理。完整能力见[什么是 DataWorks](https://help.aliyun.com/zh/dataworks/user-guide/what-is-dataworks)，平台选型见[DataWorks 平台能力与选型](knowledge://clouds/aliyun/products/dataworks/product-capabilities.md)。

## 核心选型与资源关系

- `ALIYUN::DataWorks::Project`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)）创建并管理本栈工作空间，不是只读查询或接管既有空间；常规创建仅 `ProjectIdentifier` 必填，工作空间 ID 用 `Fn::GetAtt` 读取创建返回的 `Id`（输出名差异见创建专题）。字段约束、参数映射、输出差异与条件创建见[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)。
- `ALIYUN::DataWorks::Route`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)）为 DataWorks 网络资源配置目的路由，不是通用 VPC 路由表；必填 `DestinationCidr`（string）与 `NetworkId`（integer），依赖已确认网络资源 ID；路由 ID 用 `Fn::GetAtt` 读取创建返回的 `RouteId`，不以 `Ref` 或输入回显代替（输出语义差异见创建专题）。它是创建型资源，声明不等于接管既有路由，复用网络 ID 仍是新建。新建见[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)，既有路由迁入见[迁移既有 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/migrate-network-route.md)，栈内变更失败见[排查 DataWorks 网络路由变更失败](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)。
- 两者无直接属性关联：不为 Route 虚构 `ProjectId`，不把 Project 输出当 `NetworkId`；仅真实顺序需求且引用不足时用显式依赖。
- 字段核对顺序：本目录两类型的用途、必填属性、属性类型与创建返回清单已按官方资源定义核实，常规创建可直接使用（字段已核实不免除模板自身的解析与约束校验），不必为确认它们重复调用 `GetResourceType`、文档搜索（`aliyun_doc_search`）或官方文档网页抓取；仅类型或字段未覆盖、采用非默认部署形态或校验失败时查官方资源定义与当前 schema，不按 API 参数名推断 ROS 层级；摘录取值仅作常见示例，不是完整枚举或校验白名单。元数据查询或文档检索临时不可用（如域名解析失败）不等于类型或属性不受支持，不必反复重试：已核实字段以本目录结论为准，未覆盖项以官方资源定义页为查询入口，不据此判定类型或字段不支持。
- 标识与复核：调用方明确给定的资源逻辑 ID、参数名、输出名与引用目标优先于本目录示例，不得按类型语义改名；输出读取创建返回属性时资源名与属性名的核对见对应创建专题。
- 专题取用：目标资源确实不存在（含未上线草稿、从未部署的旧模板改写、已部署栈本次新增），或调用方明确由栈新建/配置该资源且未要求纳管既有资源时，只读对应创建专题，不必读迁移专题；产品侧可能已有同类资源不构成迁移理由，也不据此把创建型声明改成仅引用既有标识。创建期参数绑定、属性类型或输出引用报错也读创建专题。调用方要求纳管或移动既有资源，或目标存在性与归属无法确认时读迁移专题；本栈路由栈更新失败读变更失败排查。单资源任务不必打开另一资源的专题，未涉及的资源专题不必通读；本目录专题均已在入口列出，按入口链接直接读取对应专题，不必再枚举目录或检索同类页面。

## 既有工作空间一次决策

按“目标空间是否已存在 → 归属是否本栈 → 除 `Tags` 外配置是否一致”一次判定：不存在走新建，旧模板改写或新增空间都无需迁移盘点；已存在但归属不明或外部管理，默认仅引用已确认标识或 ID，即使配置完全一致也不纳管；已属本栈，配置完全一致维持现状；仅 `Tags` 差异先核对列表更新语义，其余差异不能靠更新栈对齐（官方仅 `Tags` 允许更新），只能保留、仅引用或经业务确认新建。

`ProtectedMode` 等只是创建返回的只读输出，不是栈删除保护或资源删除策略。盘点与分支细节见[迁移既有 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)。

## 既有网络路由一次决策

按“目标路由是否已存在 → 归属是否本栈 → `NetworkId` 与 `DwResourceGroupId` 归属是否一致”一次判定：不存在走新建，复用已有网络 ID 也只是新建路由，不纳管旧路由；已存在但归属不明或外部管理，默认保留栈外、仅引用已确认标识，即使归属一致也不纳管，不承诺导入或改绑；已属本栈且归属一致维持现状，仅 `DestinationCidr` 差异可按更新处理；归属差异不允许更新、不能靠更新栈对齐，只能保留、仅引用，或经业务确认接受新 `RouteId` 与下游改绑后新建，不盲目删除重建。`RouteId` 等只是创建返回的只读输出，不是删除保护；本目录未核实 Route 的只读查询、导入与删除保护能力，不虚构。盘点与分支细节见[迁移既有 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/migrate-network-route.md)。
