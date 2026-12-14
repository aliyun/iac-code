# KMS 实例创建、复用与查询

判断何时购买专属 KMS 实例、何时复用已有实例，以及如何把实例 ID 与网络元数据传给下游资源。返回[阿里云密钥管理服务 KMS](knowledge://clouds/aliyun/products/kms/kms.md)主入口。

## 何时采用

- 需要独立规格、容量、网络绑定或实例级访问控制时，用 `ALIYUN::KMS::Instance` 创建专属实例。
- 已有实例且只把它作为作用域时，不创建实例资源：Key 与 Secret 用 `DKMSInstanceId` 传实例 ID，Policy 用 `KmsInstanceId` 指定作用域。
- 已有实例还需要 VPC、交换机、可用区、规格、密钥/凭据容量上限等元数据时，用 `DATASOURCE::KMS::Instance` 查询。该数据源只按 `InstanceId` 查询；只有实例名称时先在外部取得 ID。

## 创建实例的条件

- `ProductVersion` 必填，常见示例包括 `software`、`software-small`、`hardware`、`hardware-small`；完整取值与套餐含义见 [ALIYUN::KMS::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kms-instance)。
- 绑定网络时配置 `Connection`：指定后 `VpcId`、`VSwitchIds`、`ZoneIds` 均必填；列表数量上限以官方资源文档为准，创建前同时确认 VPC、交换机与可用区可用。
- `InstanceChargeType` 常见示例为 `Subscription`。选择 `Subscription` 时，`KeyNum`、`SecretNum`、`VpcNum` 成为必填；`RenewStatus=AutoRenewal` 时必须指定 `RenewPeriod`。容量、付费与续费字段按同一实例方案成套核对；完整定义见 [ALIYUN::KMS::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kms-instance)。
- `ALIYUN::KMS::Instance` 的返回属性只有 `InstanceId`。同栈创建后，用 `Fn::GetAtt` 取该值传给 `ALIYUN::KMS::Key.DKMSInstanceId`、`ALIYUN::KMS::Secret.DKMSInstanceId` 或 `ALIYUN::KMS::Policy.KmsInstanceId`。

## 复用与查询

- `DATASOURCE::KMS::Instance` 的 `InstanceId` 必填；`RefreshOptions` 可选，有效值为 `Never`（默认值）与 `Always`：`Never` 在资源栈更新时从不重新查询数据源，各 `Fn::GetAtt` 输出保持既有旧值；`Always` 在每次资源栈更新时重新查询并刷新全部返回元数据。官方定义见 [DATASOURCE::KMS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-kms-instance)。
- 刷新策略按“元数据会不会在栈外变化、是否被下游引用”判断：实例在栈外发生规格扩容（`Spec`）、密钥/凭据容量调整（`KeyNum`、`SecretNum`）或 VPC、交换机、可用区重新绑定（`VpcId`、`VswitchIds`、`ZoneIds`），且下游资源或栈输出通过 `Fn::GetAtt` 引用这些元数据时，设 `RefreshOptions: Always`，否则默认不刷新会让下游持续引用过期的规格、容量与网络绑定。即使设为 `Always`，栈外变更也要等到下一次栈更新才同步，不是实时感知。
- 元数据稳定，或实例仅作固定作用域（数据源只取 `InstanceId` 传给 Key、Secret、Policy）时，保留默认 `Never` 即可。刷新策略只决定资源栈更新时是否重新查询：它不是创建或查询失败的重试开关，设为 `Always` 也只是重新查询，不会修改实例。
- 可用 `Fn::GetAtt` 读取 `CreateTime`、`InstanceId`、`InstanceName`、`KeyNum`、`SecretNum`、`Spec`、`VpcId`、`VpcNum`、`VswitchIds`、`ZoneIds`。其中 `VpcId` 是绑定 KMS 实例的 VPC ID；栈输出或下游资源需要 `VpcId` 等元数据时，取数据源实际返回的属性，不用资源自身的 `Ref` 或回显输入 `InstanceId` 参数替代返回值。不要从实例创建资源上读取这些元数据：`ALIYUN::KMS::Instance` 只返回 `InstanceId`，没有 `VpcId` 等返回属性。
- 同栈先建实例再查询时，把实例返回的 `InstanceId` 作为数据源查询条件，并用引用关系或 `DependsOn` 保证查询发生在创建之后。
- 实例 ID 参数可选用 AssociationProperty `ALIYUN::KMS::Instance::InstanceId` 做控制台候选值关联：它只是可选的控制台元数据，不改变参数必填性，也不是数据源查询条件，仅在需要控制台关联时添加，见 [ROS 参数与 AssociationProperty](https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata/)。参数通用规范见 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 复用实例的容量核对

- 官方定义：`KeyNum` 是实例支持创建的密钥数量，`SecretNum` 是实例支持创建的凭据数量，`VpcNum` 是实例的访问管理总量。三者都是由实例规格决定的容量上限（购买或扩容时确定），不是已用量，也不是剩余量。见 [DATASOURCE::KMS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-kms-instance)。
- 该数据源的全部返回属性（完整清单见「复用与查询」）只包含实例 ID 与名称、网络绑定（VPC、交换机、可用区）、计算性能规格（`Spec`）、创建时间（`CreateTime`）与上述三个容量上限，没有任何已用量、已创建数或余量计数字段；`Spec` 的官方含义是实例的计算性能，不是容量计数。仅凭查询结果得不出剩余容量，既不能断定容量已满，也不能断定仍有余量。
- 要在已有实例内继续创建密钥或凭据，或怀疑容量不足考虑扩容、新购时，按「上限 → 实际占用 → 计划新增」核对：先用数据源确认规格上限；再经 KMS 控制台的实例详情与密钥、凭据列表（或 KMS 查询 API）另行核对实例内实际占用——已创建的密钥数、凭据数与已绑定的 VPC 数，入口见[密钥管理服务](https://help.aliyun.com/zh/kms/)；最后用「实际占用 + 本次计划新增」与对应上限比较，才能得出剩余容量结论。
- 只有实际占用加计划新增将超出对应上限时，才评估扩容提升容量；扩容无法满足需求或实例规格、网络方案不合适时，再评估新购实例。上限数值本身不是容量不足的证据，占用未核实前不要下购买结论。可扩容的字段与幅度、是否必须新购以及计费影响以官方实例管理与购买文档为准，本页不推断。
- 两类典型误读都会导致错误决策：把 `KeyNum` 等上限误当已用数，会误判容量不足而重复购买实例；误当剩余量，会高估余量做出错误的容量规划。
- 同名字段角色不同：`ALIYUN::KMS::Instance` 创建时 `KeyNum`、`SecretNum`、`VpcNum` 是购买额度输入（`Subscription` 下必填，见上文创建条件）；数据源返回的同名字段是只读规格上限，两侧都不表示使用量。数据源属性只有 `InstanceId` 与 `RefreshOptions`，不要把创建资源的 `ProductVersion`、`Connection`、`KeyNum` 等字段传给数据源。
- 栈外扩容或容量调整后，上限随规格变化，查询值何时刷新仍遵循上文刷新策略，不要拿过期上限做容量决策。

## 常见故障与配置排查

- 模板结构或资源类型报错：`DATASOURCE::KMS::Instance` 与普通资源一样声明在模板 `Resources` 段，ROS 没有独立的 `Datasources` 顶层段。数据源资源与普通资源支持的功能（引用、依赖、更新等）完全相同：可带 `Condition`、`DependsOn`，供其他资源或 Outputs 用 `Fn::GetAtt` 读取。修正资源类型或属性引用时，不要把数据源移出 `Resources` 或另造顶层段，其余条件与字段照原样保留。见[数据源资源](https://help.aliyun.com/zh/ros/user-guide/data-source-resources)与[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)。
- 查询不到实例或参数报错：核对 `InstanceId` 绑定的是已核实的实例 ID（String 参数或同栈实例创建的返回值），不是业务开关、枚举值或其他资源的 ID；逐个资源核对输入绑定、参数命名与下游引用，确认没有把另一资源的输入参数接到本资源。
- 参数类型报错：`DATASOURCE::KMS::Instance` 的输入只有 `InstanceId`（String，必填）与 `RefreshOptions`（String，可选）；承载实例 ID 的参数应声明为 `String`，参数类型按官方资源定义核对，不要凭字段名或另一资源的输入推断。类型与必填性见 [DATASOURCE::KMS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-kms-instance)。
- 必填输入声明问题：ROS 参数的实际必填性由 `Default` 决定——未设置 `Default` 且创建资源栈时未传值，ROS 会直接报错；参数定义中的 `Required` 字段仅在前端体现效果（控制台必选标记），并不影响参数校验。声明必填外部输入时写明 `Type` 并省略 `Default` 即可，不要靠添加 `Required: true` 表达必填；调用方只要求必填输入、未要求控制台展示效果，或要求只保留必要字段的最小模板时，不要额外加入这类与校验无关的前端展示字段。见 [Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
- `Fn::GetAtt` 提示属性不支持：区分创建与只读查询，创建资源只返回 `InstanceId`，元数据只能从数据源读取，返回属性清单见「复用与查询」。
- 容量结论异常：不要凭容量字段大小直接下结论，先按「复用实例的容量核对」核实实例内实际占用，再决定复用、扩容或新购。
- 元数据与实际不一致：按「复用与查询」的刷新策略核对 `RefreshOptions` 取值、最近一次栈更新与栈外变更记录，不要先当作查询故障。
- 查证顺序：字段含义、必填条件与返回属性以官方 ROS 资源文档为准（[DATASOURCE::KMS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-kms-instance)、[ALIYUN::KMS::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kms-instance)）；实例规格、容量调整与计费以 [KMS 产品文档](https://help.aliyun.com/zh/kms/)为准。不要凭字段名、API 名称或记忆推断 ROS 属性与取值。

## 易错边界

- 复用已有实例时不要再创建 `ALIYUN::KMS::Instance`，避免重复购买和引用 ID 不一致；是否确需新购按容量核对结论判断，而不是看数据源返回的容量字段大小。
- 属性名逐字区分：Key、Secret 的专属实例字段是 `DKMSInstanceId`，Policy 的作用域字段是 `KmsInstanceId`，数据源查询条件是 `InstanceId`；不得互相改写。
- 数据源只读，不创建或变更实例。默认 `Never` 下栈更新后输出仍是旧元数据，这是预期行为，不是查询故障；创建失败应从参数、权限与实例状态排查，不要试图靠改 `RefreshOptions` 解决。
- `ALIYUN::KMS::NetworkRule` 约束应用访问来源，不替代实例 `Connection` 的 VPC/交换机绑定，两者用途不同。
- 本页只提供模板侧选择与字段判断；实例库存、账号权限、地域可用性、计费结果与运行时健康须在变更前另行验证。
