# 按条件批量查询已有实例

相关入口：[轻量应用服务器产品指南](knowledge://clouds/aliyun/products/swas/swas.md)。

## 何时采用

`DATASOURCE::SWAS::Instances` 是只读数据源，查询资源栈部署地域下一台或多台已有轻量应用服务器的详细信息，不创建、修改或释放实例，筛选结果为空也不会创建实例。资源栈需要按运行状态、套餐类型、资源组、名称或实例 ID 列表批量圈定已有实例，并把结果交给输出或下游资源引用时采用；需要资源栈统一创建、变更和释放实例时选择创建类资源，数据源不能替代创建资源。

- 已确定单台实例、要读取它的镜像、磁盘、到期时间等完整字段时，改用[查询已有轻量应用服务器实例](knowledge://clouds/aliyun/products/swas/query-existing-instance.md)，不必从列表里再挑元素。
- 依赖与前提：实例必须已在部署地域存在，传入的是 SWAS 实例 ID，不是 ECS 实例 ID；属性中没有地域字段，跨地域实例要分别在对应地域的栈中查询。
- 改筛选条件或调整刷新策略只改变只读命中集合，不迁移、不改动也不纳管实例；把业务换到另一台实例、另一套餐或另一地域，或要重置、释放源实例时，迁移判断与动源前的保护见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/swas/config-migration.md)。

## 筛选条件与合法取值

五个筛选属性与 `RefreshOptions` 共六个属性均可选，可组合使用以缩小命中范围；各属性的允许更新标注、组合与名称匹配语义以[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instances)为准：

- `InstanceIds`：`List`，按实例 ID 列表精确限定查询范围，资源 schema 约束为 1 至 100 个 ID，可由调用方以 `Json` 类型参数传入并用 `Ref` 引用，不把示例中的实例 ID 当成当前可用值。超过 100 台时拆成多个数据源资源分别查询，或改用其他条件筛选。
- `InstanceName`：`String`，按实例名称筛选；需要可复现的固定集合时优先用 `InstanceIds` 显式列出。
- `PlanType`：`String`，套餐类型，合法值为 `NORMAL`（通用型）、`CAPACITY`（容量型）、`PREVIOUS`（上一代）、`MULTI_IP`（多公网 IP 型）、`INTERNATIONAL`（国际型），用于只圈定某类套餐的实例；套餐规格与价格查询见[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)。
- `ResourceGroupId`：`String`，按实例所属资源组筛选，适合按团队、业务或环境归属批量圈定实例。
- `Status`：`String`，实例状态，合法值为 `Pending`（准备中）、`Starting`（启动中）、`Running`（运行中）、`Stopping`（停止中）、`Stopped`（停止）、`Resetting`（重置中）、`Upgrading`（升级中）、`Disabled`（不可用），取值原样填写，不改写大小写或拼写。在已圈定归属范围后再筛 `Running` 只把范围缩小到运行中的实例，运行中不等于可服务；排查被禁用实例时筛 `Disabled`，结合返回的 `DisableReason` 定位原因。

组合示例：在指定资源组内筛出运行中的通用型实例。

```yaml
Type: DATASOURCE::SWAS::Instances
Properties:
  Status: Running
  PlanType: NORMAL
  ResourceGroupId:
    Ref: TargetResourceGroupId
```

## 命中范围与下游引用前的圈定

按[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instances)，没有必填的圈定条件，也没有按资源栈过滤的属性；省略条件不报错，只是放宽命中范围。查询覆盖部署地域内的已有实例，不限于本资源栈创建的资源，其他业务、其他资源栈或控制台手工创建的实例同样会被命中。

- 省略全部筛选条件时，命中部署地域内全部已有轻量应用服务器，而不是空集或仅本栈实例；仅按 `Status` 筛选（如 `Running`）同样作用于整个地域，可能混入与本业务无关的服务器。状态只回答“哪些实例在运行”，不回答“哪些实例属于本业务”；把这样的 `InstanceIds` 或 `Instances` 直接交给输出或下游资源批量引用，会把无关实例带入后续操作。
- 圈定规则：下游批量引用前，优先用 `InstanceIds` 显式列出目标实例，或用 `ResourceGroupId` 按业务、团队归属圈定；`Status`、`PlanType`、`InstanceName` 只作为显式范围之上的附加收窄，不作为归属边界。上文资源组加状态的组合示例即此用法。
- 无法预先列出 ID 时，为业务实例划定专用资源组，或先查询并核对命中集合，确认不含无关实例后把 ID 列表固化为 `Json` 参数传入。仅按状态筛选的集合还会随实例启停变化，配合 `Always` 刷新时每次栈更新可能得到不同集合，取舍见下文刷新策略。
- 仅当目的是地域级盘点、只读展示时才省略条件或保留宽条件查询，并确认下游不会对这些实例执行变更类操作。

## 两类输出的引用方式

用 `Fn::GetAtt` 读取返回属性，两类输出用途不同，属性名不能互换：

- `InstanceIds`：`List`，命中实例的 ID 列表。后续只需要 ID 集合（输出清单、传给接受 ID 列表的下游属性）时直接引用它，不必解析详情列表。
- `Instances`：`List`，每个元素是一台实例的详情。需要状态、IP、套餐等明细时才取它；元素常见字段有 `InstanceId`、`InstanceName`、`Status`、`BusinessStatus`、`DisableReason`、`PublicIpAddress`、`InnerIpAddress`、`PlanId`、`ResourceSpec`、`Image`、`NetworkAttributes`、`ResourceGroupId`、`ChargeType` 等。这些是常见示例，完整字段结构以[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instances)为准。可用 `Fn::Select` 按索引取元素再取字段，但不要依赖批量结果的排列顺序；需要单台完整字段时，用查到的 ID 另建 `DATASOURCE::SWAS::Instance` 读取更直接。

示例：用调用方提供的实例 ID 列表圈定范围，并输出命中 ID 列表供后续引用（逻辑 ID 与输出名按实际模板命名）。

```yaml
Resources:
  ScopedInstances:
    Type: DATASOURCE::SWAS::Instances
    Properties:
      InstanceIds:
        Ref: TargetInstanceIds
Outputs:
  ScopedInstanceIds:
    Value:
      Fn::GetAtt:
        - ScopedInstances
        - InstanceIds
```

## 栈更新时的刷新策略

`RefreshOptions` 控制资源栈更新时数据源是否重新查询，`Never`/`Always` 的取值语义与单实例数据源一致，见[查询已有轻量应用服务器实例](knowledge://clouds/aliyun/products/swas/query-existing-instance.md)的“查询输入与刷新”。实例可能在资源栈之外变化（新建或释放实例、启停导致 `Status` 命中集合改变、公网 IP 或到期时间变化、调整套餐或资源组），栈更新后的输出或下游配置依赖最新信息时必须显式设为 `Always`，否则读到的是上次查询的结果；只需固定引用时保持默认。代价是 `Always` 下同一模板多次更新可能得到不同集合，需要稳定引用时用 `InstanceIds` 显式限定范围，少依赖状态筛选。

刷新只发生在资源栈更新时，不是持续轮询，两次更新之间的实例变化不会自动反映。更新后结果与控制台不一致时，先确认 `RefreshOptions` 是否仍为默认 `Never`，再核对筛选条件与地域。需要在不更新栈的情况下拿最新信息时，重新触发查询，或用 `SWAS-OPEN` 的 [ListInstances](https://help.aliyun.com/zh/simple-application-server/developer-reference/api-swas-open-2020-06-01-listinstances) 核实；该接口支持以 JSON 数组传入最多 100 个实例 ID 限定范围。

## 易错边界

- 输入属性 `InstanceIds` 是筛选范围，返回属性 `InstanceIds` 是命中实例的 ID 列表；二者同名但角色不同，引用时确认取的是 `Fn::GetAtt` 返回值。
- 顶层 `Fn::GetAtt` 只能取 `InstanceIds` 或 `Instances`；`PublicIpAddress`、`InnerIpAddress`、`NetworkAttributes` 等是 `Instances` 元素内的字段，不是本类型的顶层返回属性，按顶层返回属性引用会报输出错误。迁移做源、目标地址对照需要单台公网/内网地址时，用查到的 ID 另建 `DATASOURCE::SWAS::Instance` 读取，见[新建实例迁移的地址对照与切流](knowledge://clouds/aliyun/products/swas/migration-address-cutover.md)。
- 筛选条件组合越严格，命中越少，可能没有实例匹配。按索引取 `Instances` 元素或让下游消费结果前，先确认目标地域确有匹配实例，避免引用不存在的元素。
- `PlanType` 是套餐类型分类，不是具体套餐 ID；确定 `PlanId` 仍需按地域查询套餐列表，见[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)。
- `Stopped` 是停止、`Disabled` 是不可用，排查时不要混用。
- `Running` 只回答实例运行状态，不回答能否继续承载业务；把命中实例交给下游变更前，按[查询已有轻量应用服务器实例](knowledge://clouds/aliyun/products/swas/query-existing-instance.md)的可用性核对清单逐台确认，需要完整返回字段时用查到的 ID 另建单实例数据源读取。
- 需要按环境决定是否查询时，在数据源资源和引用它的输出、资源上设置同一个 `Condition`，写法见[查询已有轻量应用服务器实例](knowledge://clouds/aliyun/products/swas/query-existing-instance.md)。

完整属性、返回值与约束见[DATASOURCE::SWAS::Instances](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instances)。
