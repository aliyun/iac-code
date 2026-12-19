# 将 AnalyticDB 湖仓版账号绑定到资源组

本页是 [AnalyticDB MySQL 版产品入口](knowledge://clouds/aliyun/products/adb/adb.md) 的资源组绑定专题，适用于 `ALIYUN::ADBLake::ResourceGroupAccountBinding`。账号创建与账号类型选择见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)；集群依赖、通用 `Ref` 与条件写法及查询回退边界见[关联 AnalyticDB 集群并核对账号配置](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。

本页的必填、更新、账号类型与输出结论依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroupaccountbinding)。未覆盖的细节（如 `Ref` 返回值、`DBClusterId` 格式约束）或报错与本页结论冲突时查官方资源文档或 ROS `GetResourceType`；查证顺序与在线不可用时的回退边界见集群专题。

## 何时采用与依赖什么

- 已有湖仓版集群和数据库账号，需要把账号绑定到资源组时使用本类型；它表示绑定关系，不创建集群、数据库账号或资源组。官方属性定义与可运行示例见 [ALIYUN::ADBLake::ResourceGroupAccountBinding](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroupaccountbinding)。
- 需要新建账号时先按集群形态选 `ALIYUN::ADBLake::Account` 或 `ALIYUN::ADB::Account`，再决定是否使用本绑定；不要用账号资源替代绑定，也不要用绑定资源创建账号。本类型属于 ADBLake 资源族，面向湖仓版集群；数仓版集群的账号与资源组关系不套用本类型，按需查对应形态的官方资源定义。
- 绑定前准备三个 String 来源：`AccountName`、`DBClusterId`、`GroupName`。复用已有对象时由调用方明确传入并核对对象存在；同栈创建时引用对应资源已核实可返回的名称或 ID，未核实输出先查官方 schema。
- 资源组若也要同栈管理：`ALIYUN::ADBLake::ResourceGroup` 的创建字段、`GroupType` 选择与可用输出见[创建 AnalyticDB 湖仓版资源组](knowledge://clouds/aliyun/products/adb/adb-resource-group.md)，完整定义查官方资源文档；不向绑定资源索取，绑定只消费资源组名称。

## 绑定前必填来源核对

- `AccountName`：目标集群内已存在的数据库账号名。可来自调用方参数，或账号资源已核实可返回的账号名；不要引用集群 ID、资源组名、密码、账号类型或启用开关。
- `DBClusterId`：目标湖仓版集群 ID。复用集群时核对集群存在且形态匹配；同栈集群引用其可返回集群 ID 的输出。
- `GroupName`：目标资源组名称。核对该名称来源与 `DBClusterId` 指向同一目标集群，并来自资源组名称参数或 `ALIYUN::ADBLake::ResourceGroup` 已核实可返回的 `GroupName`；不要把条件名、启用开关、账号名、资源组 ID 或另一资源的输入误作资源组名。
- 目标资源组必须是同集群内可绑定数据库账号的自定义资源组；产品文档说明默认资源组（如 `user_default`、`serverless`）不支持绑定数据库账号（[资源组说明](https://help.aliyun.com/zh/analyticdb/analyticdb-for-mysql/user-guide/resource-group-and-load-management/)）。需要绑定账号时先创建或选择自定义资源组。
- 三个属性均必填且为 String（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroupaccountbinding)）。承载这三个值的参数同样按 String 声明，不因名称含 `Id` 或 `Name` 改用 Number 或 Json。`Ref` 目标必须语义匹配；启用开关只进入 `Condition`，不顶替业务属性。参数命名按调用方约定，不据另一资源的输入名反推本资源属性。
- 名称规则按本资源定义核对，不与账号创建规则互推：`GetResourceType` 属性摘要给出 `AccountName` 长度 2–16、`^[a-z][a-z0-9_]{0,14}[a-z0-9]$`（小写字母开头，小写字母或数字结尾，可含下划线）；`GroupName` 长度 1–255、`^[a-zA-Z0-9][a-zA-Z0-9_-]{0,254}$`（字母或数字开头，可含大小写字母、数字、下划线与连字符）；`DBClusterId` 的已核实摘要未给格式约束。资源组名允许大写与连字符，不把账号名的小写规则套到资源组名。需要参数层前置拦截时按目标 schema 写 `MinLength`、`MaxLength`、`AllowedPattern`，不自造完整枚举或校验白名单；完整约束以本节引用的官方资源文档为准。
- 模式校验通过不代表账号、集群或资源组已存在，也拦不住语义错填；存在性、就绪状态与权限在部署期对照云端核对。

## 账号类型不限的判定

- 官方明确 `AccountName` 既可绑定数据库普通账号，也可绑定数据库高权限账号；不要在绑定前按 `Normal` 或 `Super` 排除高权限账号，也不要因此改用其他类型或额外加条件（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroupaccountbinding)）。
- `AccountType` 是账号创建资源的属性，不是本绑定资源的属性；不要为绑定额外添加 `AccountType` 来筛选账号，也不要把账号创建渠道限制反推为绑定限制。
- 若账号尚未创建，先按账号专题完成创建与授权，再绑定；绑定本身不改变账号类型或密码。

## 既有模板换绑与对象保护

面向改写既有模板、把账号换绑到另一资源组或集群且需要保护既有对象的场景。先逐项比对新旧模板的 `AccountName`、`DBClusterId`、`GroupName`，确认真正变化的字段，再按官方属性更新列分流（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroupaccountbinding)）：

- 仅更换 `AccountName`：官方允许更新，按原地更新评估；核对新账号存在且属于目标集群。除调用方明确要求外，不因换账号同时改资源组或集群。
- 换资源组或换集群：`GroupName` 与 `DBClusterId` 官方不允许更新，按绑定关系替换评估；两者同时变更同样处理，不当作原地更新。
- 换绑只迁移绑定关系：本类型用于绑定资源组与数据库账号，不创建账号、集群或资源组（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroupaccountbinding)）。若账号、集群、资源组仍需保留，模板只调整绑定资源对三者的引用，不删除、不重建这些对象。
- 保留对象的差异边界：外部对象继续由调用方参数传入，未要求删除的参数仍保留；同栈对象保留原资源声明、逻辑 ID 与已核实输出。除绑定引用和调用方明确要求的变更外，原参数、资源声明与输出保持原配置。
- 顶层模板结构同样保持原状：换绑改写不同步改写 `ROSTemplateFormatVersion` 等模板格式字段，该字段的必选性与官方取值见[关联 AnalyticDB 集群并核对账号配置](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。
- 替换评估对象是绑定关系：旧绑定是否删除、新绑定如何引用，由调用方与栈变更方案确认；执行前核对业务连接、资源组路由、授权与依赖影响。已核实摘录未说明改组或改集群触发的栈内替换与旧绑定处理细节，以官方资源文档与云端执行结果为准，不推断缺失细节。
- 账号、集群、资源组自身的字段更新规则分别见[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)与[资源组专题](knowledge://clouds/aliyun/products/adb/adb-resource-group.md)，集群通用依赖见[集群专题](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)；不因绑定字段不可更新而反推这些对象必须重建。

## 输出引用边界

- 本类型 `Fn::GetAtt` 仅支持 `GroupName`，返回资源组名称（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroupaccountbinding)）。
- 下游需要账号名或集群 ID 时，回到原始输入参数或对应账号、集群资源已核实支持的输出；不要向绑定资源取 `AccountName`、`DBClusterId` 或 `AccountType`。
- `Ref` 返回值未在已核实来源覆盖，需用时查官方资源文档；只读查询 API 的返回属性按其自身定义核对，不与 ROS 创建资源输出混用。

## 常见故障与配置排查

按症状定位首查点，再回查对应小节；账号创建的约束不套用到绑定：

- 类型或用途报错：先确认用的是绑定资源而非账号创建资源，回查「何时采用与依赖什么」。
- 必填缺失、`Ref` 报错或参数类型不对：按顺序修——先把属性指回承载该业务值的来源（账号名、集群 ID、资源组名），再按本资源属性类型核对该来源参数的声明（三者均 String），最后核对下游输出仍只取本资源支持的 `GroupName`；启用开关退回 `Condition`。逐项确认没有把另一资源的输入误作本资源属性值，回查「绑定前必填来源核对」。
- 账号名或资源组名被长度或模式校验拒绝：按本资源定义核对命名规则，资源组名允许大写字母与连字符，不把账号名的小写规则套到资源组名，回查「绑定前必填来源核对」。
- 高权限账号被前置校验拒绝：绑定不限账号类型，移除无官方依据的排除条件，回查「账号类型不限的判定」。
- 更新被拒：先比对新旧模板定位真正变化的字段，再按「既有模板换绑与对象保护」分流。
- 输出属性不存在：`Fn::GetAtt` 只取 `GroupName`，其余值回原始输入或对应资源已核实输出，回查「输出引用边界」。
- 部署期报对象不存在或权限错误：核对集群、账号、资源组的存在性、权限与就绪状态，并确认账号与资源组同属 `DBClusterId` 指向的目标集群；参数模式校验拦不住这类问题。

通用条件写法与查询回退边界见[关联 AnalyticDB 集群并核对账号配置](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。
