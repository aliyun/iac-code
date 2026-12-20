# 为 AnalyticDB 湖仓账号绑定资源组

本页是 [云原生数据仓库 AnalyticDB MySQL 版产品入口](knowledge://clouds/aliyun/products/adb/adb.md) 的资源组账号绑定专题，覆盖 `ALIYUN::ADBLake::ResourceGroupAccountBinding`。官方资源文档说明该类型用于将资源组与数据库用户绑定：`AccountName`、`DBClusterId`、`GroupName` 均必填，数据库普通账号与高权限账号均可绑定，`Fn::GetAtt` 仅返回 `GroupName`（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroupaccountbinding)）。相关专题：[账号字段](knowledge://clouds/aliyun/products/adb/adb-account.md)、[集群依赖](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)、[适用边界](knowledge://clouds/aliyun/products/adb/adb-account-scope.md)、[存量变更](knowledge://clouds/aliyun/products/adb/adb-account-change.md)。阅读边界：只做绑定选型、字段与输出核对时读本页即可；集群引用、存量账号替换与跨形态判定仅在对应场景再读相关专题。

## 何时采用

- 采用：要把 ADBLake 湖仓版集群上的既有业务数据库账号关联到指定资源组，让该账号的 XIHE SQL 查询按绑定选择资源组；产品总览的隔离能力只是背景，不把适用范围扩大到数仓版、PostgreSQL 版或其他形态。
- 查询路由边界：XIHE SQL 可用 Hint、绑定数据库账号与资源组、默认资源组指定执行资源组，优先级为 Hint > 绑定 > 默认资源组；换绑只切换账号默认查询路由，不是授权或资源组规格配置。Spark SQL 与 Spark 应用不能用绑定指定资源组，须在控制台手动选择或用 `SubmitSparkApp` 的 `ResourceGroupName` 参数（[指定执行查询的资源组](https://help.aliyun.com/zh/analyticdb/analyticdb-for-mysql/user-guide/specify-the-resource-group-to-execute-the-query)）。
- 不采用：只需要创建登录账号、管理数据库权限，或仅有成本/规格优化诉求。前者用账号资源或账号管理流程；后者先查[新建和管理资源组](https://help.aliyun.com/zh/analyticdb/analyticdb-for-mysql/user-guide/create-and-manage-resource-groups)与[湖仓版计费项](https://help.aliyun.com/zh/analyticdb/analyticdb-for-mysql/product-overview/billable-items-of-data-lakehouse-edition-v3)——产品总览的存储按量付费、计算弹性伸缩与资源隔离是产品能力（[产品文档](https://help.aliyun.com/zh/analyticdb/)），官方绑定定义只写明账号与资源组的关联，未写明会调整计费、资源组规格或计算规模（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroupaccountbinding)）。明确要把已有账号关联到已有资源组时才建立本绑定。
- 创建 `ALIYUN::ADBLake::Account` 只创建登录账号；要让业务账号使用指定资源组，需另建本绑定资源。
- 绑定不筛账号等级：普通或高权限账号均可作为 `AccountName`，账号类型按权限和管理职责选择。多个账号或账号与资源组的组合分别声明绑定，并逐项核对三个输入。同一账号能否同时绑定多个资源组未在已核实来源中说明，需要该形态时先查官方资源文档。

## 前置对象与职责边界

- 建绑定前核对目标 ADBLake 集群、目标资源组、目标数据库账号均已可解析且同属目标环境；三个必填输入是关联命令，不是创建命令。
- 绑定不创建集群、资源组或账号，也不授权。普通账号授权另做（[创建数据库账号](https://help.aliyun.com/zh/analyticdb/analyticdb-for-mysql/user-guide/create-database-accounts)）；高权限账号边界见[账号字段](knowledge://clouds/aliyun/products/adb/adb-account.md)。资源组创建、规格、启停、计费与调度查对应官方文档或 schema。
- 账号资源负责登录身份，绑定资源负责账号与资源组关联。不要把 `ALIYUN::ADBLake::Account` 的 `RamUser` 与本资源混淆：前者把 RAM 用户关联到数据库普通账号，本资源把数据库账号关联到资源组。

## 字段、输出与更新

- `AccountName`、`DBClusterId`、`GroupName` 分别是数据库账号、数据库集群 ID、资源组名称，三者均必填。
- 已核实 schema 摘录给出：`AccountName` 长度 2–16、模式 `^[a-z][a-z0-9_]{0,14}[a-z0-9]$`；`GroupName` 长度 1–255、模式 `^[a-zA-Z0-9][a-zA-Z0-9_-]{0,254}$`；`DBClusterId` 未列额外长度或模式约束。完整定义、可运行示例与版本变化以官方 schema 为准，不把账号名或集群 ID 规则类比到 `GroupName`。
- 点名输出组名时，用本绑定资源的 `Fn::GetAtt` 取 `GroupName`；本资源没有 `AccountName`、`DBClusterId` 或 `AccountType` 输出。`Ref` 返回值未在已核实来源中覆盖，不要用资源自身、账号资源或输入参数替代实际返回属性。
- 官方属性表标明 `AccountName` 允许更新，`DBClusterId` 与 `GroupName` 不允许更新；绑定变更触发替换或解绑的细节未核实，需要时查 ROS 更新栈文档与目标 schema，不按账号资源类比。

## 复用既有对象还是同栈创建

- 三个对象都复用时，三个输入经外部参数传入，部署前逐项确认对象存在且相互匹配；模板不校验库存。「必填、无默认值」用不写 `Default` 表达，不补仅影响控制台展示的 `Required: true`。
- 账号同栈创建时，绑定 `AccountName` 可引用 `ALIYUN::ADBLake::Account` 的 `Fn::GetAtt` `AccountName`，`DBClusterId` 使用与账号一致的集群 ID 引用，让绑定在账号之后创建。
- 集群或资源组同栈创建时，先查对应资源类型与可用输出；只引用可返回集群 ID 或资源组名称的表达式，没有匹配输出时不虚构属性。
- 账号被替换或账号名变更后，同步核对绑定中的 `AccountName` 或其引用，避免绑定仍指向旧账号；授权、连接与替换影响见[存量变更](knowledge://clouds/aliyun/products/adb/adb-account-change.md)。

## 排查与查证顺序

1. 先确认业务需要账号与资源组的关联，而不是仅创建登录账号，也不是成本或规格优化；仅成本或规格诉求转查资源组管理与计费资料。
2. 核对目标集群形态与 `ALIYUN::ADBLake::ResourceGroupAccountBinding` 官方定义，不凭产品总览扩大适用范围。
3. 出现输入参数错误时，逐项检查本资源的 `AccountName`、`DBClusterId`、`GroupName` 是否引用调用方点名参数或已核实输出，警惕误用另一资源的输入。
4. 出现类型或输出错误时，查该资源官方 schema 的必填字段和返回属性；不要用账号或集群资源输出清单类比，也不为只读查询虚构创建资源才有的属性。
5. 权限不足或隔离表现不符合预期时，分别查账号权限文档与资源组管理文档；本绑定只表达关联，不是授权或资源组配置资源。

主要查证入口：[资源组账号绑定 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroupaccountbinding)、[湖仓版账号 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)、[产品文档](https://help.aliyun.com/zh/analyticdb/)。链接用于来源定位；已核实的必填字段、输出与更新能力可直接支撑离线判断，字段缺失、来源冲突或需要完整示例时再查 schema。本页不宣称云端库存、授权、绑定结果或隔离效果已验证。
