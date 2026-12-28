# 查询已有 PAI-DSW 实例

`DATASOURCE::PaiDswApi::Instance` 用于按实例 ID 查询单个已有 DSW 实例的基础信息。它是只读数据源，不创建、修改或重启实例。适合调用方已经拥有实例 ID，并希望把实例属性纳入模板引用或输出的场景；需要新建 DSW 环境时，改用[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)；需要更换在用实例镜像或调整规格时，数据源不表达变更，见[迁移在用 PAI-DSW 实例的镜像与规格](knowledge://clouds/aliyun/products/pai/migrate-dsw-instance-image-spec.md)。

生成或校验 ROS 模板前先加载 `iac-aliyun` 技能。仅遇未覆盖字段、资料冲突或运行时取值问题时查[资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)。

## 实例来源

`InstanceId` 是数据源唯一的必填输入，字符串，位于 `Properties` 下。本页的必填性、`RefreshOptions` 取值与输出集合已按[数据源资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-paidswapi-instance)核实，可直接采用，不必为确认字段名或属性名再抓该页。

- **查询栈外已有实例**：由调用方通过参数（`{"Ref": "<实例ID参数名>"}`）或已核实字面量提供实例 ID。适合复用由其他流程创建并维护的实例；实例是否存在、账号是否有权限、地域是否匹配均属运行时前提，模板结构核对不能证明这些条件已满足。
- **串联同栈新建实例**：`InstanceId` 取自创建资源的引用（`{"Ref": "<创建资源逻辑ID>"}`）或其输出（`{"Fn::GetAtt": ["<创建资源逻辑ID>", "InstanceId"]}`），与 `ALIYUN::PaiDswApi::Instance` 组合。引用关系会表达先创建实例、再查询信息，无需额外 `DependsOn`。
- **换查询对象**：官方属性表把 `InstanceId` 标为允许更新，改指向另一个已有实例只需修改数据源输入并更新栈，不改动也不重建被查询实例；新指向同样要满足存在性、权限与地域前提。

### 参数与输出的声明范围

- 承载 `InstanceId` 的参数使用 `String`，要求必填时不设 `Default`。`Required` 只影响控制台的必填提示，不参与校验（见[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。按[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)核实并设置 `AssociationProperty`、标签和分组。调用方明确限定字段清单时，不自行追加说明、取值校验或数据源的可选 `RefreshOptions`。
- 需要输出被查询实例的 ID 时，用 `Fn::GetAtt` 读取数据源的 `InstanceId` 返回属性，不用输入参数替代资源返回值；`Ref` 该数据源的返回语义见下节。`InstanceId` 同时出现在官方属性表与 `Fn::GetAtt` 返回列表中，同名是官方定义而非冲突：输入项承接调用方传入的实例 ID，返回项回读查询结果，写输出时取返回项。`Instance` 只是 ROS 类型末段，既不是属性名也不是资源逻辑 ID：实例 ID 的属性名是 `InstanceId`，`Ref`/`Fn::GetAtt` 的目标是 `Resources` 下声明的逻辑 ID，输出名是 `Outputs` 下另一个键；调用方点名这些标识时逐字采用，逻辑 ID 与输出名不互相推导。

## 刷新与条件化

- `RefreshOptions`（字符串，可选）已核实 `AllowedValues` 为 `Always`、`Never`，默认 `Never`：`Never` 栈更新时不刷新数据源，`Always` 更新时重新查询。何时该改这项、栈更新后输出仍旧如何归因，见下文「排查：栈更新后输出仍是旧值」。
- `Ref` 创建资源返回实例 `InstanceId`（字符串）；`Ref` 该数据源可能返回 `String | Null`。
- 数据源与创建资源一样支持资源级 `Condition`（与 `Type`、`Properties` 同级，不是 `Properties` 内的属性）：条件为假时 ROS 跳过该数据源及相关输出，引用其输出的输出项应与数据源使用同一 `Condition`，避免条件为假时引用被跳过的数据源（[ROS 条件说明](https://help.aliyun.com/zh/ros/user-guide/conditions)）。
- `Condition` 与 `RefreshOptions` 是两条轴，不互相替代：前者决定本次栈操作是否执行该查询，后者决定栈更新时是否重查现状。条件为真而 `RefreshOptions` 仍为 `Never` 时，栈更新照样输出旧值；不要把反复更新栈或切换条件当作刷新手段。
- 数据源只控制查询时机，不控制实例生命周期；不要用它表达创建、修改或删除意图。

## 排查：栈更新后输出仍是旧值

栈外更改规格、镜像或计费后，先检查数据源的引用和刷新策略。

1. 检查 `Fn::GetAtt` 是否指向数据源逻辑 ID 和正确的返回属性，如 `EcsSpec`、`ImageUrl`、`PaymentType`。
2. 核对 `RefreshOptions` 实际值。默认 `Never` 保留上次查询结果，无需重建实例。
3. 需要每次栈更新重查时，设 `Properties.RefreshOptions` 为 `Always` 并更新栈，再比对实际结果。
4. 修改刷新策略只改变查询时机。实际变更见[镜像与规格调整](knowledge://clouds/aliyun/products/pai/migrate-dsw-instance-image-spec.md)。
5. 仍异常时，确认栈更新已执行，检查 `InstanceId`、实例存在性、权限和地域。查错对象时修正输入并更新栈。其他异常见[资源定义与取值核对](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)。

取值、默认值与允许更新标注依据[数据源资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-paidswapi-instance)。

## 输出与创建资源的差别

数据源可通过 `Fn::GetAtt` 输出：`Accessibility`、`Datasets`、`EcsSpec`、`ImageUrl`、`InstanceId`、`InstanceName`、`Labels`、`PaymentType`、`WorkspaceId`。

该集合是创建资源输出的子集，不含 `EnvironmentVariables`、`UserVpc`、`InstanceUrl`、`JupyterlabUrl`、`TerminalUrl`、`WebIDEUrl`。需要这些属性时必须对创建资源使用 `Fn::GetAtt`，对数据源写这些属性名会校验失败；栈外已有实例需要这些信息时，先查[PAI 官方文档](https://help.aliyun.com/zh/pai/)并核对官方资料。`PaymentType` 在两类资源中都是输出属性，不是输入属性，不要写入任何一方的 `Properties`。复用已有实例时可用该返回值核对现状付费方式，但先按上文「排查：栈更新后输出仍是旧值」确认结果时点（缺省 `Never` 不随栈更新重查），再按[选择 PAI-DSW 实例计费方式](knowledge://clouds/aliyun/products/pai/choose-dsw-instance-billing.md)判断是否匹配当前负载的时长与稳定性；数据源只读，不改变计费方式。

## 输入限制

- 数据源必填输入是 `InstanceId`，不是 `EcsSpec`、`ImageUrl`、`InstanceName`；不要复制创建资源的必填字段。
- `InstanceId`（`String`）只承接实例 ID 来源：调用方点名的实例 ID 参数，或创建资源的 `Ref`/`Fn::GetAtt`；不要绑到业务开关、条件名或其他非实例 ID 字段。
- `RefreshOptions` 属于数据源；`SaveImage`、`EnvironmentVariables`、`UserVpc` 属于创建资源，不能混写。
- `InstanceName` 的命名约束只作用于创建资源的输入；数据源没有 `InstanceName` 输入，只输出查询到的名称。
- 查询结果只代表查询时点的属性；栈更新后输出仍旧的归因与处置见上文「排查：栈更新后输出仍是旧值」。
