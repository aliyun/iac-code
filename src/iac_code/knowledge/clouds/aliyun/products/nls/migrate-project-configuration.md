# 项目配置迁移与既有项目保护

产品入口：[智能语音交互 NLS](knowledge://clouds/aliyun/products/nls/nls.md)。

## 何时采用

- 既有 NLS 项目已承载线上调用，需要调整 `Name`、`ProjectType`、`SdkType` 或 `Description`，或要把项目配置改由新模板、新栈交付时，按本页规划迁移，不要直接改动承载线上调用的项目。
- 未上线的草稿、纯模板结构调整，或不改配置、只让新模板继续使用既有项目（由栈外传入既有标识），或没有既有线上调用需要保护、只是新建项目时，都不属于迁移，按[创建 NLS 项目并引用项目标识](knowledge://clouds/aliyun/products/nls/create-and-reference-project.md)执行，不必展开本页；目标配置取值判断见[选择 NLS 项目类型与 SDK 类型](knowledge://clouds/aliyun/products/nls/select-project-type-and-sdk.md)。
- 本页已包含迁移所需的全部约束、顺序与保护规则；关联专题仅在需要对应细节时读取，不必为完成迁移判断逐页展开。

## 约束依据

- 当前[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nls-project)将 `Name`、`ProjectType`、`Description`、`SdkType` 全部标为不允许更新，且未提供导入既有项目的属性：改配置不能指望原地修改生效，新模板声明 `ALIYUN::NLS::Project` 只会新建项目，不会“接管”既有项目。
- 官方定义未说明修改不允许更新的属性时栈的具体行为（报错还是替换、替换时旧项目如何处置），不要把任一种行为当作已确认事实；触碰旧栈前先用 ROS 更改集等预览方式核对实际更新行为，见[ROS 官方文档](https://help.aliyun.com/zh/ros/)。
- `Fn::GetAtt` 返回各自项目的标识：新建项目得到新的 `AppKey` 与 `ProjectId`；旧 `AppKey` 不会自动指向新配置，调用方不切换就仍落在旧项目上。

## 迁移顺序与每步核对项

改配置按“新建承载 → 显式切换并验证 → 单独处置旧项目”规划，每步核对完成后再进入下一步：

1. 盘点既有项目：记录旧 `AppKey`、`ProjectId`、当前配置与模型绑定，列出全部调用方和下游依赖（其他资源、Outputs、应用配置）及计费归属，并核对旧项目是否仍由某个 ROS 栈管理。
2. 新建项目承载目标配置：在新模板或新栈声明新的 `ALIYUN::NLS::Project`（或按控制台流程新建），写入目标 `Name`、`ProjectType` 等属性，用 `Fn::GetAtt` 输出新 `AppKey`、`ProjectId`。不改旧项目资源属性，不复用其资源声明或逻辑 ID（避免模板变更或栈清理误动既有线上项目），也不移除其声明；新旧并存是预期状态，旧项目保持原样。进入切换前确认新项目的控制台服务配置与模型绑定已按目标能力就绪（ROS 只创建项目，能力规划见[规划语音能力与 NLS 项目](knowledge://clouds/aliyun/products/nls/plan-speech-capabilities-and-projects.md)）。
3. 调用方显式切换并验证：逐个调用方把旧 `AppKey` 替换为新 `AppKey`，用真实业务请求验证调用结果符合目标配置，按第 1 步清单逐项对账，确认没有漏切的调用方。新旧 `AppKey` 在调用方配置中分开管理，切换与验证期间保留旧项目可用，作为切回旧 `AppKey` 的回退路径。切换 `AppKey` 不需要更换 AccessKey 或令牌机制，见[调用 NLS 服务与管理访问令牌](knowledge://clouds/aliyun/products/nls/call-nls-and-manage-token.md)。
4. 确认旧项目不再被使用：以调用监控或日志确认旧 `AppKey` 无流量（含定时任务与离线作业），下游引用、Outputs 与外部系统均已指向新项目或已下线。
5. 单独处置旧项目：退役是切换验证完成后的独立步骤，不与切换合并在同一次变更里，不得先删旧项目再切调用方。项目删除不可恢复，见[创建和管理智能语音交互项目](https://help.aliyun.com/zh/isi/user-guide/manage-projects/)；处置前再次核对调用方、模型配置与依赖。

## 迁移期间保护既有项目

- 旧项目在栈外管理时，不进入新模板的管理范围：资源没有导入属性（见上节“约束依据”），不要为“接管”在新模板声明资源指向旧项目，也不要把既有项目标识写进新资源属性当作导入；仅复用既有项目时由栈外传入标识，见[创建 NLS 项目并引用项目标识](knowledge://clouds/aliyun/products/nls/create-and-reference-project.md)。
- 旧项目由既有栈管理时，切换验证完成前该栈保持不动：不更新其属性、不从模板移除该资源、不删除该栈；任何栈更新或清理动作前，先按「约束依据」用更改集等预览是否触及仍承载线上调用的旧项目。
- 保护范围不只是模板：切换验证完成前也不要在控制台改动旧项目的服务配置或模型绑定，使用旧 `AppKey` 的线上调用会立即受这类改动影响。

## 官方资料

- [ALIYUN::NLS::Project 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nls-project)
- [创建和管理智能语音交互项目](https://help.aliyun.com/zh/isi/user-guide/manage-projects/)
- [ROS 官方文档](https://help.aliyun.com/zh/ros/)（更改集与更新行为核对属于 ROS 通用能力）
