# 按条件批量查询已有实例

相关入口：[轻量应用服务器产品指南](knowledge://clouds/aliyun/products/swas/swas.md)。

## 何时采用

`DATASOURCE::SWAS::Instances` 是只读数据源，查询资源栈部署地域下一台或多台已有轻量应用服务器的详细信息，不创建、修改或释放实例。资源栈需要按运行状态、套餐类型、资源组、名称或实例 ID 列表批量圈定已有实例，并把查询结果交给输出或下游资源引用时采用。

- 已确定单台实例、要读取它的镜像、磁盘、到期时间等完整字段时，改用[查询已有轻量应用服务器实例](knowledge://clouds/aliyun/products/swas/query-existing-instance.md)，不必从列表里再挑元素。
- 需要资源栈统一创建、变更和释放实例时选择创建类资源，数据源不能替代创建资源；筛选结果为空也不会创建实例。

依赖与前提：实例必须已在部署地域存在；传入的是 SWAS 实例 ID，不是 ECS 实例 ID。属性中没有地域字段，查询范围限定在资源栈部署的地域，跨地域实例要分别在对应地域的栈中查询。

## 筛选条件与合法取值

以下筛选属性均可选、允许更新，可组合使用以缩小命中范围；组合与名称匹配语义以[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instances)为准：

- `InstanceIds`：`List`，按实例 ID 列表精确限定查询范围，资源 schema 约束为 1 至 100 个 ID。列表可由调用方以 `Json` 类型参数传入并用 `Ref` 引用，不把示例中的实例 ID 当成当前可用值。超过 100 台时拆成多个数据源资源分别查询，或改用状态、套餐类型、资源组等条件筛选。
- `InstanceName`：`String`，按实例名称筛选。需要可复现的固定集合时优先用 `InstanceIds` 显式列出。
- `PlanType`：`String`，套餐类型，合法值为 `NORMAL`（通用型）、`CAPACITY`（容量型）、`PREVIOUS`（上一代）、`MULTI_IP`（多公网 IP 型）、`INTERNATIONAL`（国际型）。用于只圈定某类套餐的实例；套餐规格与价格本身的查询见[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)。
- `ResourceGroupId`：`String`，按实例所属资源组筛选，适合按团队、业务或环境归属批量圈定实例。
- `Status`：`String`，实例状态，合法值为 `Pending`（准备中）、`Starting`（启动中）、`Running`（运行中）、`Stopping`（停止中）、`Stopped`（停止）、`Resetting`（重置中）、`Upgrading`（升级中）、`Disabled`（不可用）。只引用可服务实例时筛 `Running`；排查被禁用实例时筛 `Disabled`，再结合返回的 `DisableReason` 定位原因。取值按上述合法值原样填写，不改写大小写或拼写。

组合示例：在指定资源组内筛出运行中的通用型实例。

```yaml
Type: DATASOURCE::SWAS::Instances
Properties:
  Status: Running
  PlanType: NORMAL
  ResourceGroupId:
    Ref: TargetResourceGroupId
```

## 两类输出的引用方式

用 `Fn::GetAtt` 读取返回属性，两类输出用途不同，属性名不能互换：

- `InstanceIds`：`List`，命中实例的 ID 列表。后续只需要 ID 集合（输出清单、传给接受 ID 列表的下游属性）时直接引用它，不必解析详情列表。
- `Instances`：`List`，每个元素是一台实例的详情。需要状态、IP、套餐等明细时才取它；元素常见字段有 `InstanceId`、`InstanceName`、`Status`、`BusinessStatus`、`DisableReason`、`PublicIpAddress`、`InnerIpAddress`、`PlanId`、`ResourceSpec`、`Image`、`NetworkAttributes`、`ResourceGroupId`、`ChargeType` 等。这些是常见示例，完整字段结构以[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instances)为准。可用 `Fn::Select` 按索引取元素再取字段，但不要依赖批量结果的排列顺序；需要单台完整字段时，用查到的 ID 另建 `DATASOURCE::SWAS::Instance` 读取更直接。

示例：筛出运行中实例并输出其 ID 列表供后续引用（逻辑 ID 与输出名按实际模板命名）。

```yaml
Resources:
  RunningInstances:
    Type: DATASOURCE::SWAS::Instances
    Properties:
      Status: Running
Outputs:
  RunningInstanceIds:
    Value:
      Fn::GetAtt:
        - RunningInstances
        - InstanceIds
```

## 栈更新时的刷新策略

`RefreshOptions` 控制资源栈更新时数据源是否重新查询，合法值为 `Never`（默认）与 `Always`，与单实例数据源语义一致：

- `Never`（默认）：更新资源栈时从不刷新数据源，引用结果停留在上次查询的快照。实例集合与所引用字段稳定、只需固定引用时保持默认即可。
- `Always`：更新资源栈时始终重新查询。实例可能在资源栈之外发生变化（新建或释放实例、启停导致 `Status` 筛选命中集合改变、公网 IP 或到期时间变化、调整套餐或资源组），而栈更新后的输出或下游配置依赖最新信息时，必须显式设为 `Always`，否则拿到的是过期结果。
- 取舍代价：`Always` 让输出随查询时刻的真实状态变化，同一模板多次更新可能得到不同集合；需要稳定引用时用 `InstanceIds` 显式限定范围，少依赖状态筛选。

刷新只发生在资源栈更新时，不是持续轮询；两次更新之间的实例变化不会自动反映。更新后结果与控制台不一致时，先确认 `RefreshOptions` 是否仍为默认 `Never`，再核对筛选条件与地域。需要在不更新栈的情况下拿到最新信息时，重新触发查询，或用 `SWAS-OPEN` 的 [ListInstances](https://help.aliyun.com/zh/simple-application-server/developer-reference/api-swas-open-2020-06-01-listinstances) 查询指定地域实例详情核实；该接口支持以 JSON 数组传入最多 100 个实例 ID 限定范围。

## 易错边界

- 输入属性 `InstanceIds` 是筛选范围，返回属性 `InstanceIds` 是命中实例的 ID 列表；二者同名但角色不同，引用时确认取的是 `Fn::GetAtt` 返回值。
- 筛选条件组合越严格，命中越少，可能没有实例匹配。按索引取 `Instances` 元素或让下游消费结果前，先确认目标地域确有匹配实例，避免引用不存在的元素。
- `PlanType` 是套餐类型分类，不是具体套餐 ID；确定 `PlanId` 仍需按地域查询套餐列表，见[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)。
- `Stopped` 是停止、`Disabled` 是不可用，排查时不要混用。
- 需要按环境决定是否查询时，在数据源资源和引用它的输出、资源上设置同一个 `Condition`，写法见[查询已有轻量应用服务器实例](knowledge://clouds/aliyun/products/swas/query-existing-instance.md)。

完整属性、返回值与约束见[DATASOURCE::SWAS::Instances](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instances)。
