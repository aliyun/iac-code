# SAE 命名空间查询刷新与迁移前运行态复核

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)，与[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)配套：迁入分支由产品入口单点分流；本页决定前置检查用的查询结果何时可信、何时刷新、何时重新核实。单项查询定位、属性可选性与完整输出列表见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)，发布单状态判读见[SAE 命名空间常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-namespace-troubleshooting.md)。若排查场景是更换标识后盘点仍见旧目标，先完成本页刷新判断，再转[SAE 命名空间换标识后盘点仍见旧目标的条件排查](knowledge://clouds/aliyun/products/sae/sae-namespace-old-target-after-id-change.md)。

## 何时采用

- 承载既有应用的命名空间准备迁入（导入纳管）、替换、删除或改绑网络，要用 `DATASOURCE::SAE::Namespace` 的输出判断「现在能否安全动」时。
- 该数据源已声明在栈内，后续栈更新会复用其输出，而这些输出会被当作迁入、替换或破坏性动作的前置检查依据时。

只做批量盘点或只读接线、不用输出做迁入/替换判断时，不必读本页（见[存量 SAE 命名空间批量盘点](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)与[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)）。

## 刷新策略：默认不随栈更新重查

依据 [DATASOURCE::SAE::Namespace 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace)：

- `RefreshOptions` 默认 `Never`：更新资源栈时从不刷新数据源，`AppCount`、`LastChangeOrderRunning`、`LastChangeOrderStatus`、`VpcId` 等输出仍是上次查询时点的快照；栈更新成功不代表这些输出已更新。
- 显式设置 `Always` 才在每次更新资源栈时重新查询，输出随该次更新取到新值。
- 数据源输出是查询时点的快照，不会自行变化；反复读同一输出仍是上次取值。

选择顺序：先决定是否需要当前状态。需要栈更新输出参与检查，写 `RefreshOptions: Always`；只保留上次快照可不写该属性，但要把旧值当“上次已知快照”说明，不当实时值；真正执行迁入或破坏性动作，无论之前是否刷新过，都在动作前重新核实。

## 何时沿用、何时刷新、何时重查

- **可沿用**：`NamespaceId`、`NameSpaceShortId`、`BelongRegion` 等标识输出用于接线与身份核对——命名空间 ID 创建后不支持修改（[创建资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-namespace#concept-2547422)）。若怀疑对象已被删除或重建，先重查确认仍命中。
- **先刷新或重查再作断言**：`VpcId`、`VSwitchId`、`SecurityGroupId` 等网络字段可经控制台切换（切换前提见[管理命名空间](https://help.aliyun.com/zh/sae/manage-namespaces-2-0)），`NamespaceName`、`NamespaceDescription` 也可更新；旧值不能当作当前绑定或当前名称。
- **必须刷新或重查**：`AppCount`、`LastChangeOrderRunning`、`LastChangeOrderStatus` 等运行态字段随应用部署与发布变化；「当前无应用」「当前无运行中发布单」的判断不能依据旧输出。
- **依赖栈更新输出做前置检查**：显式设置 `RefreshOptions: Always`，让每次栈更新都重查，避免用旧快照决定纳管或替换。最短局部片段（仅展示位置，非完整模板；默认省略该属性即为 `Never`）：

```json
"NamespaceQuery": {
  "Type": "DATASOURCE::SAE::Namespace",
  "Properties": {
    "NamespaceId": "<目标命名空间ID>",
    "RefreshOptions": "Always"
  }
}
```

- **栈外动作前仍须重新核实**：`Always` 只覆盖栈更新时点的刷新；执行导入更改集、替换或删除命名空间、改绑网络、清理应用前，用贴近动作时点的一次新查询确认 `AppCount` 与发布单状态仍符合预期，不能把旧输出当作当前无应用或无运行中发布单的证据。

## 迁入或替换前的复核顺序

1. **先确认对象**：核对 `NamespaceId`、`NameSpaceShortId`、`BelongRegion` 与目标一致，避免把其他环境的结果用于本环境。
2. **再看应用占用**：读取同一份查询结果中的 `AppCount`。非零值说明目标承载应用，先完成应用迁移或清理规划；旧结果为零不能证明现在仍为零。
3. **再看发布单运行态**：整组读取 `LastChangeOrderRunning`、`LastChangeOrderId`、`LastChangeOrderStatus`。有运行中发布单时，等待或处理完发布后重新查询；无运行中发布单不等于没有应用，也不等于发布成功，判读规则见[SAE 命名空间常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-namespace-troubleshooting.md)。
4. **再核对网络影响**：涉及替换或改绑网络时，读取 `VpcId`、`VSwitchId` 等网络输出，并确认它们属于本次要影响的目标；不要跨查询拼接应用数与网络信息。
5. **复核后再执行**：把通过条件绑定在重新核实后的同一份结果上；动作与查询之间又发生发布、应用创建或删除时，旧结论失效，需要再查。

## 刷新不等于导入，也不等于防误删

- 刷新只更新查询结果：设置 `Always` 不改变数据源只读性质，不把命名空间纳入栈管理，也不触发迁入；导入路径与更改集机制见[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。
- 防误删靠 `DeletionPolicy: Retain` 等保护机制，与刷新策略互不替代；「已刷新」不等于「已保护」，两者分别配置。
- 运行态字段怎么判读（发布单三字段整组读取、占用与运行中的区别、成功与否回到发布单本身核对）见[SAE 命名空间常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-namespace-troubleshooting.md)。

## 易错边界

- 默认 `Never` 下把栈更新后的旧 `AppCount`、`LastChangeOrderRunning`、`LastChangeOrderStatus` 当当前值。
- 把 `RefreshOptions: Always` 当作导入纳管、删除保护或生命周期接管：它只让栈更新时重查数据。
- 用上一次查询的「无应用/无发布单」输出直接批准替换、删除或改绑，动作前不重查。
- 只改 `RefreshOptions` 不重查就断言运行态：刷新只发生在栈更新时点，其余时刻仍可能变化。
- 用旧输出中的 `AppCount=0` 或「无运行中发布单」证明现在可以纳管、替换或删除。
- 跨两次查询拼接运行态字段，或把单次快照当持续状态。
- 已核对 `AppCount` 为 0 就跳过 `Retain` 等保护配置：占用检查与删除保护是两件事。
- 在 `ALIYUN::SAE::Namespace` 上读取应用数或发布单字段：这些是数据源输出，创建资源仅输出 `NamespaceId`。
