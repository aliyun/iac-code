# 模板核验与元数据查询

返回[云存储网关产品入口](knowledge://clouds/aliyun/products/cloudstoragegateway/cloudstoragegateway.md)。本页集中云存储网关 ROS 模板的字段查证顺序、工具回退与重试、模板命名与参数元数据处理、引用核对和离线核验口径；字段约束本身见[网关部署与配置决策](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)、[查询与复用网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md)与[为既有网关启用日志](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-logging.md)。

## 查询顺序与工具回退

1. 先读产品入口、专题与随任务提供的离线官方摘要，直接取用已核实的字段与约束。目标资源的必填属性、取值与输出清单若在专题或离线摘要中已完整给出（未标注截断/待核对），据此直接写模板，不再调用 `GetResourceType` 或文档搜索做「二次确认」；例如 StorageBundle 创建资源与单数数据源的必填输入、刷新策略与输出清单已在[查询与复用网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md)完整列出。只有字段被截断、未覆盖或来源冲突时，才进入下面的在线查证。
2. 字段未覆盖、说明截断或版本存疑时，先查官方 schema 与文档，确认后再写入模板：资源 schema 用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`。
3. 环境未提供 `aliyun_api`、只有 API 元数据/文档工具时，改用 `aliyun_api_doc(product="ros", action="GetResourceType", detail="full")`。
4. 文档搜索用 `aliyun_doc_search`（ROS 传 `category_id=28850`）；摘要不够时再用 `web_fetch` 获取完整官方文档。
5. 本产品各类型的官方 schema 入口：[Gateway](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway)、[GatewayLogging](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gatewaylogging)、[StorageBundle 创建资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-storagebundle)、[StorageBundle 单数数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundle)、[StorageBundles 列表数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundles)。各资源在官方摘要中被截断的字段已在对应专题逐一标注待核对清单与查询入口，确认后再写入模板。

6. 资源字段核验走 ROS 的 `GetResourceType`（`product="ros"`），不要改查 CloudStorageGateway 产品自身的 API 元数据（如 `CreateStorageBundle`）来推断 ROS 属性：工具对本产品无默认 API 版本，未显式提供版本会直接报错；确需产品 API 元数据时须显式指定版本，且 API 参数不等于 ROS 属性。

## 重试与临时故障

- 元数据查询（如 `GetResourceType`）返回「临时不可用」时，短暂等待后重试同一调用一次；仍失败则报告临时故障，不得据此判定 API 或资源类型不受支持。
- 文档搜索出现网络/DNS 临时错误（如 name resolution 失败）时同样至多重试一次，优先使用已提供的离线官方产品知识，避免重复无效搜索；仍失败则按已核实来源编写并显式标注未确认项，不臆造取值。
- 元数据查询与文档搜索在同一轮同时报临时不可用/网络错误时，视为本轮在线查证通道不可用：直接转用已核实的离线来源，不再逐个工具试探。
- 同一查证目标重试一次仍失败后，本轮不再重复同一失败调用序列（含换关键词重搜、稍后再试）；用已核实来源完成模板，把未确认项与其官方查证入口写入交付说明。重复失败既不说明资源不受支持，也不构成继续重试的理由。

## 模板命名与参数必填口径

- 用户明确指定的资源逻辑 ID、参数名、取值列表与属性清单逐字保留，不得改名、加后缀或用示例名称替代；`Ref`/`Fn::GetAtt` 必须使用这些 ID。专题示例中的逻辑 ID 仅为占位符，不构成默认命名。
- 复核时先识别调用方是否已指派逻辑 ID：凡以「〈名称〉 对应 〈产品〉 的 〈资源类型〉」这类名称在前、类型在后的措辞把某名称绑定到某资源类型，或直接写明逻辑 ID 的，被指派的名称就是该资源的逻辑 ID，须逐字作为 `Resources` 的键；不得把该名称误读为动词或输出名前缀，也不得因「未见逻辑 ID 字样」而改用类型短名、示例名或自拟名。同一逻辑 ID 同时决定按调用方命名规则派生的参数名、下游 `Ref`/`Fn::GetAtt` 的资源目标与 `Condition` 挂载锚定的资源：认错一处会连锁造成资源键、参数命名、输出引用与条件挂载同时错位，复核须按调用方给定的名称把四处一并核对，而不是只查 JSON 能否解析。逐个资源确认绑定后，再确认各资源的输入来自其自身 schema 而非另一资源（创建资源与数据源的同名属性区别见[查询与复用网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md)）。
- 仅补充用户要求、必填或条件必填的属性，不主动补写可选默认值；用户明确指定的模式、版本或规格应落实到对应 ROS 属性并显式写入，即使等于服务默认值。
- 参数必填性只由「不提供 `Default`」表达：调用方要求参数由其提供、必须传值时，参数定义省略 `Default` 即已满足。[官方参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)确认 `Required` 键仅影响控制台前端的必填展示，不影响参数校验。调用方把参数描述为「必填」「无默认值的必填参数」是对传值义务的要求，不是对 `Required` 键的要求，不得据此补写 `"Required": true`；仅当调用方逐字指定 `Required` 这个键及其取值时才写入该键。也不添加其他未经官方 schema 或通用参数规范确认的参数键。调用方明确限定「仅使用要求的字段」时，该限定优先于通用参数规范的元数据建议：参数定义只保留调用方要求或按其规则派生的键（类型、以不写 `Default` 表达的必填性、其指定的 `NoEcho`/`AllowedValues` 等）；`Description`、`Label`、`AssociationProperty` 等元数据即使是官方合法键，未经调用方指定也不自行补写——「键在官方规范中合法」不等于「调用方要求」，复核须逐参数对照调用方的字段与元数据清单，而不是只查键是否合法。
- 参数级 `AllowedValues` 区分两种来源：用户明确指定取值列表时（含自定义选择类参数，其取值并非产品属性枚举），按给定取值与顺序逐字写入，不增删、不改名；自行主动添加的 `AllowedValues` 属可选增强，仅可复用官方已给出的枚举（如 `Location` 的 `Cloud`/`On_Premise`、`Type` 的 `File`/`Iscsi`），官方未枚举取值的属性（如 `Category`）不得编造取值列表。用户未要求且参数全部由调用方提供时可不写 `AllowedValues`，避免对调用方取值施加额外约束。
- 用户明确限定资源/参数/属性清单时逐项落实，不擅自增删，也不删除既有非目标资源；官方条件必填约束与用户清单冲突时，仍按清单交付并在交付说明中提示部署期约束未满足（见[网关部署与配置决策](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)的「集群与地域依赖」）。

## 参数元数据降级（AssociationProperty / Label / ParameterGroups）

通用参数元数据（`AssociationProperty`、`Label`、`ParameterGroups` 等）按通用模板参数规范编写，见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。ROS 通用参数规范要求「所有参数必须添加 `AssociationProperty`」；本产品离线摘要未给出这些资源的产品级 `AssociationProperty` 取值，不得臆造产品特定的关联值。该要求与取值未确认冲突时按此决断：先查官方 schema/文档确认产品级取值；查询临时失败且重试一次后仍不可用时，省略 `AssociationProperty`，保留 `Label` 与 `ParameterGroups` 分组，并在交付说明中注明产品级关联值未确认；省略该控制台元数据不影响 JSON 语法与引用结构的离线检查，不得为凑齐元数据而编造取值。

## 引用表达式核对

- `Ref`：可引用已声明资源、已声明参数或支持的 ROS 伪参数（具体清单以 ROS 官方文档为准）。
- `Fn::GetAtt`：只能获取已声明资源（含数据源）的合法输出属性，不能把参数或伪参数当作被取属性的资源；属性名必须来自该类型的官方输出清单（各资源输出清单见对应专题）；`ALIYUN::CloudStorageGateway::GatewayLogging` 无 `Fn::GetAtt` 输出，不得为其写任何取属性表达式。两个运算符的合法目标集合不同，不得合并或混用。
- 单数/复数数据源的类型名与输出清单不得混用；列表输出不得整体传给单值属性（见[查询与复用网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md)）。

## 离线核验清单

逐项核对：

1. 模板 JSON 语法可解析；完整模板的 `ROSTemplateFormatVersion` 为 `"2015-09-01"`。
2. 必填与条件必填属性齐全：Gateway 的 `Category`、`Location`、`Name`、`Type`；单数数据源的 `StorageBundleId`；集群创建资源的 `StorageBundleName`；GatewayLogging 的 `GatewayId`、`SlsProject`、`SlsLogstore`。属性名、类型、枚举（`Location`、`Type`、单数数据源 `RefreshOptions`）、范围（`PublicNetworkBandwidth` 5–200）、长度（Gateway `Description` 0–255、集群 `StorageBundleName` 1–60、集群 `Description` 0–128）符合官方 schema，枚举拼写精确；同名属性在不同资源间的约束不互通。
3. 条件必填与适用性：Gateway 未写 `ResourceRegionId` 时 `StorageBundleId` 已提供；`Location` 与云上专用字段（`GatewayClass`/`VSwitchId`/`PublicNetworkBandwidth`）的适用性一致。
4. `Ref`/`Fn::GetAtt` 目标合法（见上节「引用表达式核对」）；资源/输出上的 `Condition` 名称已在 `Conditions` 中声明，引用被条件化资源属性的表达式置于匹配的条件下，用户要求声明的条件全部存在（含未被引用的条件），条件控制细则见[查询与复用网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md)。
5. 环境未提供 `aliyun_api`/`ros_stack` 在线工具时无法执行 `ValidateTemplate`：完成本节离线核对，并在交付说明中注明未做在线校验。
6. 参数定义只含调用方要求或按其规则派生的键：必填以不写 `Default` 表达；`Required` 仅在调用方逐字指定该键时出现；`NoEcho`、`AllowedValues` 等键按调用方要求或上节允许的可选增强口径写入；调用方限定「仅使用要求的字段」时，`Description`、`Label` 等官方合法但未指定的元数据键一律不写入（口径见上节「模板命名与参数必填口径」）。
7. 离线校验只证明语法、引用与 schema 约束，不等同于云端验证：集群/交换机存在性、库存、权限、部署与运行时健康未经部署验证，不得宣称已验证。
