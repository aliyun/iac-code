# 配置变更与既有资源保护

返回 [AgentRun 产品入口](knowledge://clouds/aliyun/products/agentrun/agentrun.md)。本页承接入口“更新已部署资源栈先分类再变更”的结论，只展开 `ALIYUN::AgentRun::Template` 在已部署资源栈上的配置调整与沙箱类型迁移操作。逐属性“允许更新”标记以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template)为准；类型选型、配套必填子项与字段核实读对应专题，模板文本局部修改的保留与回读见[条件创建与结果引用](knowledge://clouds/aliyun/products/agentrun/conditional-deployment-and-outputs.md)。

## 分类边界

- 允许更新的顶层属性共 18 个（不可更新属性与变更决策见主入口「核心选型」），常用三组：规格与沙箱行为（如 `Cpu`、`Memory`、`DiskSize`）、内容与执行配置（如 `TemplateConfiguration`、`ContainerConfiguration`）、配套云服务接入（如 `OssConfiguration`、`NasConfig`、`NetworkConfiguration`）。
- “允许更新”只表示支持原地修改，不放宽取值约束：规格下限与单位见[选择沙箱类型与运行规格](knowledge://clouds/aliyun/products/agentrun/sandbox-type-and-sizing.md)，配套必填子项见[接入配套云服务](knowledge://clouds/aliyun/products/agentrun/cloud-service-integration.md)。
- `TemplateConfiguration` 允许更新，但内部结构随 `TemplateType` 变化；迁移沙箱类型不是“只改配置”，须走下节决策路径。
- 嵌套子字段的更新标记官方摘录未逐项给出，需要时按[Schema 核实与降级处理](knowledge://clouds/aliyun/products/agentrun/schema-verification.md)查官方 schema 或 `GetResourceType`。

## 改动 TemplateName 或 TemplateType 的决策路径

核实途径为[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template)或 `GetResourceType`；官方未给出默认 `Disabled`（未开启替换更新）下本资源的具体报错行为，不得臆断为替换或失败，也不得把未核实结论写入交付说明；最终是修改、替换还是报错，以更改集预览和 API 实际返回为准。

替换更新开关：官方 [UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack) / [CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset) 定义 `ReplacementOption`——变化属性不支持修改更新时，`Enabled` 允许替换更新（删除后重建，物理 ID 变化），`Disabled`（默认）不允许；修改更新（物理 ID 不变）优先于替换更新；`CreateChangeSet` 中该参数仅在更改集类型为 `UPDATE` 时生效。控制台在**配置参数**页**配置资源栈**区块单击**启用**开启，见[如何替换更新资源](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)。

按业务目标选择路径：

- **保留既有模板与物理 ID（推荐）**：不在原资源上改这两个属性。改名或迁移类型（如 `CodeInterpreter` 换 `Browser`）时新增一个模板资源：新逻辑 ID、新 `TemplateName`、目标 `TemplateType`，按新类型重组 `TemplateConfiguration`（选型见上文规格专题）；先验证新模板可用、切换业务引用，再按下节决定旧资源去留，切换完成前不删旧资源。
- **接受删除重建**：显式 `ReplacementOption: Enabled`，并确认物理 ID 变化影响——`Fn::GetAtt` 的 `TemplateId`、`TemplateArn` 随新资源变化（输出边界见[条件创建与结果引用](knowledge://clouds/aliyun/products/agentrun/conditional-deployment-and-outputs.md)），持有旧 ID 的外部系统需同步核对；替换前先完成下节预览与保护检查。

## 变更前预览：用更改集，不靠离线校验

- 对目标资源栈创建更改集（`CreateChangeSet`，指定 `ChangeSetType=UPDATE`、目标资源栈与新模板），更新生效前预览新增、修改、删除的资源及关键资源是否被替换或删除；只有 `ExecuteChangeSet` 执行成功后更新才生效，看完预览不等于已更新，执行前可检查、修改模板或放弃更改集。见[使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)与[什么是更改集](https://help.aliyun.com/zh/ros/user-guide/change-set-management/)。
- 更改集只显示变化，不保证更新成功：不检查账号限制、权限不足、更新不支持更新的资源，这些仍会导致失败；失败时 ROS 尝试回滚到原始状态（见 [CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset) 使用限制）。
- 仅部分状态的资源栈支持创建更改集，常见如 `CREATE_COMPLETE`、`UPDATE_COMPLETE`，完整清单见[使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)。
- 预览逐项确认：目标模板资源是否被标记替换或删除；同栈其他资源是否被连带改动；若将被替换，依赖其 `Fn::GetAtt` 输出的下游引用是否需调整。

## 既有资源保护

三层保护作用范围不同，不要混用：

- **资源级保留（`DeletionPolicy: Retain`）**：删栈或从栈中移除资源时保留物理资源本身；默认 `Delete` 会随移除/删栈一并删除。`DeleteStack` 可用 `RetainResources` 指定保留资源，但已配置 `Retain` 的资源无论是否列入都会保留。`DeletionPolicy` 是资源级属性，与 `Type`、`Properties` 平级，不要写进 `Properties`。见[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)与[从资源栈中移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)。最短片段（`TemplateName` 为已声明参数）：

```json
"AgentTemplate": {
  "Type": "ALIYUN::AgentRun::Template",
  "DeletionPolicy": "Retain",
  "Properties": {"TemplateName": {"Ref": "TemplateName"}}
}
```

- **栈级删除保护**：控制台资源栈信息页开启，或调用 [SetDeletionProtection](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-setdeletionprotection)（`Enabled`/`Disabled`，默认 `Disabled`），防整个资源栈误删；嵌套栈的删除保护跟随父栈，需在父栈操作。见[启用删除保护](https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection)。
- **资源栈策略**：限制更新过程中哪些资源允许被更新，防意外更新或删除，见[如何使用资源栈策略](https://help.aliyun.com/zh/ros/user-guide/stack-policies)。
- **组合措施**：变更前落实保留与删除保护，用更改集确认无非预期删除/替换，留存当前模板与参数备份以便回滚；从模板移除旧资源声明会触发删除流程，先落实保留措施再移除。

保护措施的边界：

- 栈删除保护不阻止栈内资源的更新、替换或移除；资源级保留靠 `DeletionPolicy`，两层不能互相替代。
- `Retain` 官方语义覆盖删栈与从栈移除资源两种场景；替换更新的删除步骤能否靠它保留旧资源官方未说明，替换前先用更改集预览并向官方文档核实，不要当作更新替换时旧资源必然保留的保证。
- 保留下来的模板脱离栈管理，后续变更需自行管理或按官方流程[将现有资源导入资源栈](https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack)，避免长期漂移。
