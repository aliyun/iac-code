# 选择 DataWorks 工作空间模式

新建空间时按隔离与发布需求选择 `ProjectMode`，调用方已指定时沿用。字段见[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)，既有空间升级见[迁移既有 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)。

本页只处理首次创建工作空间前的简单/标准模式选择。调用方已显式指定 `ProjectMode` 时按指定值成稿，不改写语义；已创建空间的模式差异与升级可行性先走迁移专题，不在创建模板里删除重建。

## 官方依据

- [`ALIYUN::DataWorks::Project`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project) 定义 `ProjectMode` 为可选 Integer：`2` 是默认值，表示简单工作空间模式；`3` 表示标准工作空间模式；该属性不允许栈更新。省略时得到简单模式，不是“待定模式”。
- [简单模式与标准模式工作空间的区别](https://help.aliyun.com/zh/dataworks/user-guide/differences-between-workspaces-in-basic-mode-and-workspaces-in-standard-mode)说明：简单模式仅有生产环境；标准模式有开发与生产环境，需分别为两个环境创建物理隔离的数据源才能隔离，开发环境任务默认不周期调度，发布到生产环境后才自动调度。官方允许任一模式体验 DataWorks，但建议实际开发使用标准模式，以实现代码、计算资源、权限隔离与发布流程管控。
- [工作空间概述](https://help.aliyun.com/zh/dataworks/user-guide/workspace-management)将工作空间作为任务开发和成员权限管理的基本单元，并同样建议实际开发选择标准模式；[创建工作空间](https://help.aliyun.com/zh/dataworks/user-guide/create-a-workspace)将模式选择表达为是否开启生产、开发环境隔离：开启即标准模式，关闭即简单模式，生产环境建议开启隔离。摘录取值是官方说明的常见示例，不是完整校验白名单，目标环境校验失败时以当前资源定义为准。
- [创建工作空间](https://help.aliyun.com/zh/dataworks/user-guide/create-a-workspace)还说明：系统内置的 `default_workspace` 是权限开放、无环境隔离的简单模式空间，仅用于快速体验、严禁用于生产。该内置空间由系统自动生成，不属于本栈资源；但它与省略 `ProjectMode` 的默认结果同为简单模式，可见按默认值创建不能当作生产流程基线。

## 创建前选择条件

- **默认 `2`（简单模式）**：适合体验或验证。开发与生产共用环境和数据源，开发人员可直接编辑生产任务。两个简单空间加跨空间发布可近似隔离，但生产代码仍有多个更新入口。
- **`3`（标准模式）**：适合需要代码、计算资源、数据源或权限隔离的开发和生产项目。开发人员提交代码，项目所有者、管理员或运维等角色负责发布到生产。
- **不按规模推断**：官方判定围绕环境隔离与发布流程，不以团队人数、任务数量或数据量作为模式条件。未给出这些业务条件时不据此选择 `3`。
- **不把模式当引擎选型**：简单/标准模式不选择 MaxCompute、EMR、Hologres 等计算引擎，也不决定数据源类型。引擎与数据源在创建空间后另行绑定。

## 默认值与不可更新

- 业务未指定模式时，不要依赖“之后用栈更新修正”；官方资源定义将 `ProjectMode` 标记为不可更新。发现默认简单模式不满足隔离需求时，不能用栈更新把 `2` 改成 `3`。
- 业务明确要求标准模式时显式写 `ProjectMode: 3`；调用方要求使用默认值时可显式写 `2`，但这仍表示简单模式，不表示生产发布流程已配置。
- 产品侧提供简单→标准升级路径，但不是栈更新：官方[工作空间模式升级](https://help.aliyun.com/zh/dataworks/user-guide/upgrade-a-workspace-from-the-basic-mode-to-the-standard-mode)仅允许阿里云主账号执行，MaxCompute 场景需先准备可用开发项目并自行迁移数据，升级不可逆。该操作不自动回写模板；边界见迁移专题。
- `ProjectMode` 是 Integer，取值 `2`/`3`，不要写成字符串或中文值；参数层仅在调用方明确要求校验时添加对应约束。

## 模式选择不等于配置完成

选择或默认 `ProjectMode` 只决定工作空间的环境组织方式，不等于以下事项已完成：

- 引擎、数据源或网络访问已绑定；创建空间后仍需绑定计算资源并创建数据源。
- 成员、角色或权限已配置；简单与标准模式都不会自动完成成员授权。
- 调度资源组、任务运行资源、任务或发布策略已就绪；标准模式只提供隔离与发布形态。
- `EnvTypes` 等返回值反映创建结果的环境形态，不应用作引擎绑定、权限或调度配置已完成的验收依据。
- `DisableDevelopment` 控制开发角色，`IsAllowDownload` 控制查询结果下载；二者是独立字段，不能替代模式选择。

以上边界与官方[创建工作空间](https://help.aliyun.com/zh/dataworks/user-guide/create-a-workspace)的后续步骤一致：创建后需另行绑定计算资源、添加空间成员，再进入数据开发与调度配置。
