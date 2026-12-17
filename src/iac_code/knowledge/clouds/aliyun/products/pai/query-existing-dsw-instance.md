# 查询已有 PAI-DSW 实例

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

`DATASOURCE::PaiDswApi::Instance` 用于按实例 ID 查询单个已有 DSW 实例的基础信息。它是只读数据源，不创建、修改或重启实例。适合调用方已经拥有实例 ID，并希望把实例属性纳入模板引用或输出的场景；需要新建 DSW 环境时，改用[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)；需要更换在用实例镜像或调整规格时，数据源不表达变更，见[迁移在用 PAI-DSW 实例的镜像与规格](knowledge://clouds/aliyun/products/pai/migrate-dsw-instance-image-spec.md)。

## 最短查阅路径

调用方已明确 `DATASOURCE::PaiDswApi::Instance` 与只读语义时，产品主入口＋本页共两页即完整查阅清单：先确认 `InstanceId` 来源，再按调用方字段清单声明参数，最后用 `Fn::GetAtt` 读取返回属性，读完即写模板、不追加查阅。本页已覆盖输入、参数声明范围、刷新策略、输出集合与引用边界；「必填参数/无默认值」等参数级措辞也按本页处理，不因此打开创建专题或[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)。仅未覆盖、冲突或运行时取值才进入核对页，其余重复查阅的边界见入口查阅路径。

## 实例来源

`InstanceId` 是数据源唯一的必填输入，字符串，位于 `Properties` 下。本页的必填性、`RefreshOptions` 取值与输出集合已按[数据源资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-paidswapi-instance)核实，可直接采用，不必为确认字段名或属性名再抓该页。

- **查询栈外已有实例**：由调用方通过参数（`{"Ref": "<实例ID参数名>"}`）或已核实字面量提供实例 ID。适合复用由其他流程创建并维护的实例；实例是否存在、账号是否有权限、地域是否匹配均属运行时前提，模板结构核对不能证明这些条件已满足。
- **串联同栈新建实例**：`InstanceId` 取自创建资源的引用（`{"Ref": "<创建资源逻辑ID>"}`）或其输出（`{"Fn::GetAtt": ["<创建资源逻辑ID>", "InstanceId"]}`），与 `ALIYUN::PaiDswApi::Instance` 组合。引用关系会表达先创建实例、再查询信息，无需额外 `DependsOn`。

### 参数与输出的声明范围

- 调用方限定“仅使用要求的字段”时，承载 `InstanceId` 的 `String` 参数只保留类型定义且不设 `Default`（无默认值即必填），不补 `Description`、`Label` 等未要求字段，也不为数据源补未被要求的可选 `RefreshOptions`。`Required`、`AllowedValues`、`AllowedPattern`、`NoEcho`、`AssociationProperty` 等参数级字段仅在调用方明确点名时添加；“必填”语义用“不设 `Default`”表达，不因该字样补 `Required: true`（`Required` 仅是控制台展示提示，不参与校验，见[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)），也不由数据源字段约束默认复制其他声明。调用方未限定字段清单时不受此限。
- 需要输出被查询实例的 ID 时，用 `Fn::GetAtt` 读取数据源的 `InstanceId` 返回属性，不用输入参数替代资源返回值；`Ref` 该数据源的返回语义见下节。`InstanceId` 同时出现在官方属性表与 `Fn::GetAtt` 返回列表中，同名是官方定义而非冲突：输入项承接调用方传入的实例 ID，返回项回读查询结果，写输出时取返回项。`Instance` 只是 ROS 类型末段，既不是属性名也不是资源逻辑 ID：实例 ID 的属性名是 `InstanceId`，`Ref`/`Fn::GetAtt` 的目标是 `Resources` 下声明的逻辑 ID，输出名是 `Outputs` 下另一个键；调用方点名这些标识时逐字采用，逻辑 ID 与输出名不互相推导。

## 刷新与条件化

- `RefreshOptions`（字符串，可选）已核实 `AllowedValues` 为 `Always`、`Never`，默认 `Never`。`Never` 表示栈更新时不刷新数据源，`Always` 表示更新时重新查询；需要每次更新后读取最新属性时才显式启用 `Always`。
- `Ref` 创建资源返回实例 `InstanceId`（字符串）；`Ref` 该数据源可能返回 `String | Null`。若数据源与某个条件绑定，引用其输出的输出项应与数据源使用同一 `Condition`，避免条件为假时引用被跳过的数据源；条件为假时 ROS 跳过该数据源及相关输出。
- 数据源只控制查询时机，不控制实例生命周期；不要用它表达创建、修改或删除意图。

## 输出与创建资源的差别

数据源可通过 `Fn::GetAtt` 输出：`Accessibility`、`Datasets`、`EcsSpec`、`ImageUrl`、`InstanceId`、`InstanceName`、`Labels`、`PaymentType`、`WorkspaceId`。

该集合是创建资源输出的子集，不含 `EnvironmentVariables`、`UserVpc`、`InstanceUrl`、`JupyterlabUrl`、`TerminalUrl`、`WebIDEUrl`。需要这些属性时必须对创建资源使用 `Fn::GetAtt`，对数据源写这些属性名会校验失败；栈外已有实例需要这些信息时，先查[PAI 官方文档](https://help.aliyun.com/zh/pai/)并核对官方资料。`PaymentType` 在两类资源中都是输出属性，不是输入属性，不要写入任何一方的 `Properties`。复用已有实例时可用该返回值核对现状付费方式，再按[选择 PAI-DSW 实例计费方式](knowledge://clouds/aliyun/products/pai/choose-dsw-instance-billing.md)判断是否匹配当前负载的时长与稳定性；数据源只读，不改变计费方式。

## 容易踩的坑

- 数据源必填输入是 `InstanceId`，不是 `EcsSpec`、`ImageUrl`、`InstanceName`；不要复制创建资源的必填字段。
- `RefreshOptions` 属于数据源；`SaveImage`、`EnvironmentVariables`、`UserVpc` 属于创建资源，不能混写。
- `InstanceName` 的命名约束只作用于创建资源的输入；数据源没有 `InstanceName` 输入，只输出查询到的名称。
- 查询结果代表查询时点的属性；`RefreshOptions=Never` 时，栈更新不会自动反映实例在栈外的后续变化。
