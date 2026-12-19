# 排查 DataWorks 工作空间与资源组绑定提交失败与结果不明

返回[大数据开发治理平台 DataWorks 产品入口](knowledge://clouds/aliyun/products/dataworks/dataworks.md)，字段定稿与既有绑定迁移见[工作空间与资源组关联](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)。本页只处理栈新建 `ALIYUN::DataWorks::ResourceGroupRelation` 的提交前校验报错、提交后报错或结果不明；空间自身失败见[排查 DataWorks 工作空间创建与配置失败](knowledge://clouds/aliyun/products/dataworks/workspace-troubleshooting.md)，路由更新失败见[排查 DataWorks 网络路由变更失败](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)。

[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-resourcegrouprelation)已核实：`ProjectId` 为 Integer、必填、不可更新；`ResourceGroupId` 为 String、必填、不可更新；`Fn::GetAtt` 无返回值。官方摘录未核实产品侧绑定查询入口、同一绑定对重复声明的结果，以及移除声明或删栈是否解绑。本页只按可核对记录分流并给出停止条件，不承诺云端绑定已生效或未生效。

## 第一步：先用栈事件判断是否已提交

- 取证入口：ROS 控制台资源栈事件，或 [ListStackEvents](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-liststackevents) 按本资源逻辑 ID 过滤；过滤参数以接口文档为准。
- 记录事件时间与标识、`Status`、`StatusReason`、`PhysicalResourceId`。`PhysicalResourceId` 非空只说明栈侧已有该资源记录，不是产品侧绑定生效证据。
- 无本资源创建事件，且报错来自模板解析、参数或引用校验：请求尚未提交，走分支一。
- 已出现本资源事件（进行中、成功或失败均算）：请求已提交，走分支二。事件仍在进行中时先等待或刷新记录，不加第二个声明；事件状态只用于判断阶段，不替代产品侧归属证据。

## 分支一：提交前核对两项必填输入

可核对记录：该资源的 `Type` 与 `Properties`、两个输入的实际来源、参数 `Type`、是否设默认值与是否多写未点名的参数字段、同栈 Project 的输出引用，以及报错指向的具体字段。

- `ProjectId`：Integer，参数用 `Number`，取已确认的工作空间 ID；不用 `ProjectIdentifier`、显示名、资源组 ID、路由 ID 或凭格式猜出的字符串。
- `ResourceGroupId`：String，参数用 `String`，取已确认的资源组唯一标识；不与 Project 的可选 `ResourceGroupId` 或 Route 的 `DwResourceGroupId` 互换。
- 同栈新建空间时，空间 ID 取 `ALIYUN::DataWorks::Project` 创建返回的 `Id`；确需顺序而引用不足时用显式依赖，不虚构字段。
- 输出不得读取本类型不存在的 `Fn::GetAtt` 属性；调用方指定直接引用资源逻辑 ID 时按其要求写 `Ref`。
- 参数字段与调用方要求逐项对齐：“无默认值的必填参数”用不设 `Default` 表达；`Required` 只影响前端、不影响参数校验，调用方未点名时不写。

停止条件：修正字段、来源、类型或引用并通过模板校验后再提交；不改原因原样重提。字段仍未覆盖时查当前官方资源定义，不按 API 参数名补造。

## 分支二：提交后先核对归属证据，再决定动作

可核对记录：

1. 栈侧：本逻辑 ID 的事件状态、原因、时间与物理 ID，以及栈中是否已有同一逻辑资源或同一绑定对（同一 `ProjectId` 与 `ResourceGroupId`）声明。
2. 产品侧：DataWorks 控制台或[产品文档](https://help.aliyun.com/zh/dataworks/)中可定位的工作空间当前绑定资源组记录。具体绑定查询入口未核实，不能虚构接口名或把查询失败当作未绑定。
3. 输出侧：模板是否误把 `Fn::GetAtt` 当作本类型的返回来源，或把 `Ref` 回显当作绑定状态。

判定规则：

- 无 `Fn::GetAtt` 返回、输出为空、查询不到或 `Ref` 回显都不能单独判定未绑定；它们同样不是绑定成功的证据。
- 栈事件成功只说明栈侧动作到达该状态；栈事件失败也不等于产品侧一定未建立绑定。绑定结论需产品侧归属证据。
- 栈内已有同一绑定对或同一逻辑资源时，不新增第二个声明；重复声明结果未核实。
- 需要移除声明、删栈或“清理”时先核对[资源与 `DeletionPolicy` 说明](https://help.aliyun.com/zh/ros/user-guide/resources)和[从资源栈移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)；移除是否解绑未核实，不用删栈代替核实。

按证据分支处置：

- 产品侧记录确认目标空间已绑定预期资源组：记录来源、时间与观察值后停止，不重复声明、不移除、不删栈。
- 产品侧确认未绑定，且栈侧无既有关联资源记录：修正已定位原因后审阅一次更改集或提交一次修正后的创建；仍不承诺云端结果。
- 产品侧确认未绑定，但栈侧已有本逻辑资源或同一绑定对的既有记录：不补第二个声明、不删栈清理；先按事件 `StatusReason`、两项输入与产品侧记录来源定位原因，定位到模板或输入问题时修正既有声明并审阅一次更改集后再提交；需换输入时转[工作空间与资源组关联](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)的新建与改绑决策；删除或替换既有声明前先核实移除语义，未核实时不删除。
- 产品侧显示其他绑定、归属不明或外部管理：转[既有绑定迁移决策](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md#既有绑定迁移决策)，不单方面重复声明或删除。
- 产品侧证据不可得或绑定查询入口未定位：停在“待核实”，记录缺口；不重试、不重复声明、不删栈。

## 证据缺口与停止条件

- 绑定查询入口未定位：待核实。不得用无 `Fn::GetAtt` 返回、栈输出为空或接口调用失败推断未绑定。
- 重复声明结果未核实：不为排错对同一绑定对补第二个声明，也不假设幂等。
- 移除声明或删栈是否解绑未核实：不用删除动作验证语义；确需处置时先核对官方资源与移除说明，并审阅更改集。
- 两项输入不可更新：发现想换空间或换资源组时，不在原关联上改属性重试，转[工作空间与资源组关联](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)的迁移与新建决策。

## 常见误判

- 把模板校验失败当作云端绑定失败，未定位阶段就原样重提。
- 把无 `Fn::GetAtt` 返回、输出为空、引用回显或查询失败当作未绑定，直接重复声明或删栈。
- 把栈事件成功、失败文字或栈输出当作产品侧绑定结果。
- 用 `ProjectIdentifier`、Project 的 `ResourceGroupId`、Route 的 `DwResourceGroupId` 或路由 ID 替代本类型输入。
- 给必填参数添加 `Required` 或其他调用方未要求字段，把“无默认值”误写成前端必填标记。
- 把同栈 Project 失败误判为关联资源问题，未先查空间阶段。
