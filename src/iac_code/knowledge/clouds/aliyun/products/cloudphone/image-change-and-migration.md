# 云手机镜像变更与迁移决策

返回产品入口：[无影云手机（CloudPhone）自定义镜像](knowledge://clouds/aliyun/products/cloudphone/cloudphone.md)。

## 何时采用

更新既有资源栈中的 `ALIYUN::CloudPhone::Image` 配置：改镜像名称或描述、更换镜像来源实例、迁移到新实例后切换下游引用，或需要在更新与清理中保护既有镜像不被误删。

## 先核对：每个字段允许不允许更新

官方属性表（https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudphone-image）的“允许更新”列：

- `InstanceId`：必填，不允许更新。它是镜像的创建来源实例，不是可切换的指向。
- `ImageName`：可选，允许更新。
- `Description`：可选，允许更新。

由此分出两条路径：改名/改描述是原资源的原地更新；更换来源实例不能通过更新原资源完成。不要假设 ROS 会原地换源或在未启用替换更新时自动重建；替换更新的通用语义与执行前核查见下文。

## 决策路径

1. 逐项列出本次变更涉及的属性，对照上述允许更新语义（或目标环境 `GetResourceType` 返回的 schema）确认每项是否允许更新。
2. 仅变更 `ImageName`、`Description`（包括把其 `Ref` 切换到另一个参数）：在原资源上原地更新，保留逻辑 ID、`InstanceId` 与其余既有字段；新取值仍须满足命名/描述约束（见[创建与查询云手机自定义镜像](knowledge://clouds/aliyun/products/cloudphone/image-create-and-query.md)）。原地更新不产生新镜像、不产生新 `ImageId`，下游引用无需切换。
3. 变更包含 `InstanceId`：保留旧镜像资源的声明与逻辑 ID 不动，另行声明一个新的 `ALIYUN::CloudPhone::Image`（新逻辑 ID）指向新实例，命名按业务需要显式提供并满足约束；把下游引用（`Outputs`、其他资源对其 `ImageId` 的引用）切换到新资源的 `{"Fn::GetAtt": ["<新镜像资源逻辑ID>", "ImageId"]}`。下游若经 `DATASOURCE::CloudPhone::Image` 读取镜像元数据，该数据源的 `ImageId` 必填但允许更新（官方属性表：https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudphone-image），可原地把查询目标改指新镜像，不必新建数据源；数据源本身只读，改查询目标不会保留或删除任何镜像。
4. 切换或清理前，用返回属性 `Usage`（镜像是否已运行在云手机实例中）核查旧镜像是否仍被实例使用，仍在使用时不要移除旧镜像；用 `Progress`（镜像制作进度）确认新镜像制作进度符合预期，官方摘录未给出进度与 `Usage` 的取值枚举，具体取值以官方返回值说明与实际返回为准，不得臆造。`Usage` 只表达“是否已运行在实例中”，不是引用计数，不能仅凭它断定旧镜像可安全废弃。对栈外已有镜像，可声明 `DATASOURCE::CloudPhone::Image` 按旧镜像 `ImageId` 只读查询 `Usage`、`Status` 等属性辅助核查；该数据源 `RefreshOptions` 默认 `Never`（栈更新时不刷新），要在本次栈更新中重新读取这些输出须显式写 `Always`（取值语义见[创建与查询云手机自定义镜像](knowledge://clouds/aliyun/products/cloudphone/image-create-and-query.md)），否则不能把更新后读到的数据源输出当作已重新核查的结果。
5. 确认旧镜像不再被使用、下游引用已全部切换并验证后，再决定旧资源去留；移除前先做删除保护（见下）。

## 替换更新的通用语义与更改集预览

ROS `UpdateStack` 提供 `ReplacementUpdate` 参数，官方说明为“当资源属性不支持修改更新时，可以使用替换更新改变资源属性。替换更新会删除资源后重新创建资源，新资源物理 ID 会发生变化”（https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack）。这意味着对不允许更新的 `InstanceId` 走替换更新会先删除旧资源，旧镜像可能随之被删除；需要保留旧镜像的迁移场景不要依赖替换更新，保守做法是保留旧资源声明、新增资源。

替换更新需要在更新流程中显式开启：官方控制台路径是在资源栈更新流程的“配置资源栈”区块，单击替换更新旁的“启用”（https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource）。

执行前用更改集预览更新对资源栈的影响（是否删除或替换关键资源）；创建更改集时可配置“是否启用替换更新”，更改集执行成功后更新才真正生效（https://help.aliyun.com/zh/ros/user-guide/create-a-change-set）。该资源替换更新的实际云端结果以更改集预览与实际执行为准。

## 保护既有镜像不被误删

ROS 通用删除保护规则（官方 Resources 文档：https://help.aliyun.com/zh/ros/user-guide/resources）：

- 资源声明 `DeletionPolicy: Retain` 后，从资源栈移除该资源或删除资源栈时保留资源本身；`DeletionPolicy: Delete` 则在移除资源的同时删除资源。`DeletionPolicy` 是资源级通用属性，与 `Type`、`Properties` 平级，不写在 `Properties` 内。
- 调用 `DeleteStack` 时，`Retain` 的资源不论是否加入 `RetainResources` 参数都会保留；`Delete` 的资源由 `RetainResources` 是否包含该资源决定是否保留。
- 从栈中移除资源时，官方步骤要求：待移除资源未设置 `DeletionPolicy` 或设置为 `Delete` 时，先把策略改为 `Retain` 再移除，防止误删（https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack）。迁移期间给旧镜像资源设置 `Retain`，避免切换引用、移除旧资源或删栈时把仍被实例使用的镜像一并删除。

边界：该保护只约束 ROS 删栈与移出栈行为，不是对镜像本身的锁定，栈外的其他删除渠道不受此属性约束；处置旧镜像前仍需结合 `Usage` 核查与业务确认。`Retain` 在替换更新中是否同样保住旧镜像未见官方明确说明，不要据此断言，换源时优先走“保留旧资源＋新增资源”路径。

## 最短局部片段

尖括号为占位符，非完整模板。

原地改描述（把引用切到新参数，其余字段保留）：

```json
"Description": { "Ref": "<新的描述参数名>" }
```

保护旧镜像：

```json
{
  "<旧镜像逻辑ID>": {
    "Type": "ALIYUN::CloudPhone::Image",
    "DeletionPolicy": "Retain",
    "Properties": { "InstanceId": { "Ref": "<原实例ID参数名>" } }
  }
}
```

下游数据源原地改查询目标并在更新时刷新：

```json
{
  "<数据源逻辑ID>": {
    "Type": "DATASOURCE::CloudPhone::Image",
    "Properties": {
      "ImageId": { "Fn::GetAtt": ["<新镜像资源逻辑ID>", "ImageId"] },
      "RefreshOptions": "Always"
    }
  }
}
```

## 容易踩的坑

- 把改 `InstanceId` 当成“原地换来源”：该字段不允许更新，更新原资源无法完成换源，需新建镜像并切换引用。
- 只核对属性必填性、不看“允许更新”列，导致把换源需求写进原资源的更新。
- 把改名/改描述当成会生成新镜像的操作：它们是允许更新的原地更新，不产生新 `ImageId`。
- 未核查 `Usage` 就删除旧镜像；或移除旧资源时未设置 `Retain`，镜像随资源移除被一并删除。
- 以为用数据源查询旧镜像就能保护它：数据源是只读查询，不产生保留效果；保护依赖 `DeletionPolicy`。
- 依赖替换更新完成换源却想保留旧镜像：替换更新会删除后重建，物理 ID 变化，旧镜像可能被删除。
- 凭 API/SDK 参数推断 ROS 属性的必填性或更新语义；以官方属性表与 ROS `GetResourceType` 为准。
