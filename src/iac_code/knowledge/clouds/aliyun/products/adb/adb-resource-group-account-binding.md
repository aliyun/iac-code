# 为 AnalyticDB 湖仓账号绑定资源组

本页是 [云原生数据仓库 AnalyticDB MySQL 版产品入口](knowledge://clouds/aliyun/products/adb/adb.md) 的资源组账号绑定专题，覆盖 `ALIYUN::ADBLake::ResourceGroupAccountBinding`。官方资源文档说明该类型用于将资源组与数据库用户绑定；`AccountName`、`DBClusterId`、`GroupName` 均必填，数据库普通账号与高权限账号均可绑定，`Fn::GetAtt` 仅返回 `GroupName`（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroupaccountbinding)）。账号创建、命名、密码、类型与引擎取值见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)；集群依赖与输入边界见[关联 AnalyticDB 集群与账号依赖](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)；跨引擎或跨形态判定见[确认 AnalyticDB 账号适用边界](knowledge://clouds/aliyun/products/adb/adb-account-scope.md)。

## 何时显式建立绑定

- 采用绑定：目标是 ADBLake（湖仓版）集群上的业务数据库账号要与专用资源组关联，用资源组承接在线分析与离线处理等负载隔离安排。产品总览说明 AnalyticDB 具备离线处理与在线分析资源隔离能力（[AnalyticDB 产品文档](https://help.aliyun.com/zh/analyticdb/)）；这只是业务背景，不把本绑定扩大到数仓版、PostgreSQL 版或其他形态，适用对象仍按 ADBLake 资源定义与目标集群核对。
- 不采用绑定：只需要创建登录账号并管理数据库权限，没有资源组关联目标。此时按账号资源或账号管理流程处理，不为了模板显得完整而添加绑定资源。
- 关键判定：创建 `ALIYUN::ADBLake::Account` 只创建登录账号，不建立资源组绑定。若交付目标是让业务账号使用指定资源组隔离负载，仅有账号资源不够，须另建 `ALIYUN::ADBLake::ResourceGroupAccountBinding`。
- 绑定不筛账号等级：`AccountName` 可指向数据库普通账号或高权限账号。账号类型仍按权限和管理职责选择，不因绑定改变；普通账号的数据库授权边界见[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)。
- 多个账号或多个账号与资源组的组合需要分别声明绑定资源，并逐项核对三个输入。已核实摘录未说明同一账号可同时绑定多个资源组，需要该形态时先查官方资源文档，不自行扩展。

## 前置对象与职责边界

- 建绑定前核对三件事都已可解析且属于同一目标环境：目标 ADBLake 集群、目标资源组、目标数据库账号。`DBClusterId`、`GroupName`、`AccountName` 是绑定资源的必填输入，不是创建命令。
- 绑定不创建集群、资源组或数据库账号，也不授予数据库权限。普通账号的数据库权限仍须单独授权；高权限账号的权限边界与配额见[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)。资源组的创建、规格、启停与作业调度细节不在本页范围，需要时查对应官方产品文档或 ROS 资源 schema。
- 账号资源与绑定资源职责不同：账号资源负责登录身份，绑定资源负责账号与资源组的关联，两者不能互相替代。调用方只要求创建账号或只要求绑定资源组时，先分清目标资源，不把绑定当成账号属性。
- 不要把 `ALIYUN::ADBLake::Account` 的 `RamUser` 与本资源混淆：前者把 RAM 用户关联到数据库普通账号，本资源把数据库账号关联到资源组，两者不能互相替代。

## 必填字段与输出边界

- 三个属性均必填，缺一即不符合资源定义：`AccountName`（绑定的数据库账号）、`DBClusterId`（数据库集群 ID）、`GroupName`（资源组名称）（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroupaccountbinding)）。
- 已核实 schema 摘录给出：`AccountName` 长度 2–16，模式 `^[a-z][a-z0-9_]{0,14}[a-z0-9]$`；`GroupName` 长度 1–255，模式 `^[a-zA-Z0-9][a-zA-Z0-9_-]{0,254}$`。`DBClusterId` 摘录未列额外长度或模式约束，仍须使用实际集群 ID。完整定义、可运行 YAML/JSON 示例与后续版本变化以官方资源 schema 为准，不把账号名或集群 ID 规则类比到 `GroupName`。
- 点名输出组名时，用本绑定资源的 `Fn::GetAtt` 取 `GroupName`；该资源没有 `AccountName`、`DBClusterId` 或 `AccountType` 输出。`Ref` 的返回值在已核实来源未覆盖，不要用资源自身、账号资源或输入参数替代实际返回属性。
- 官方属性表标明 `AccountName` 允许更新，`DBClusterId` 与 `GroupName` 不允许更新。该矩阵只描述绑定资源；账号资源自身的替换规则不同，仍按[变更 AnalyticDB 账号配置与换集群迁移](knowledge://clouds/aliyun/products/adb/adb-account-change.md)处理。绑定变更触发替换或解绑的细节未在已核实来源中覆盖，需要时查 ROS 更新栈文档与目标资源 schema，不凭账号资源类比。

## 复用既有对象还是同栈创建

- 三个对象都复用：`AccountName`、`DBClusterId`、`GroupName` 经外部输入传入，部署前逐项确认对象存在且相互匹配；字面量或参数不会让模板自动校验库存，错误通常到部署阶段暴露。调用方要求「必填、无默认值」时，参数不写 `Default` 即为必填，不因此补写仅影响控制台展示的 `Required: true`，完整口径见[关联 AnalyticDB 集群与账号依赖](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。
- 账号同栈创建：绑定的 `AccountName` 可引用 `ALIYUN::ADBLake::Account` 的 `Fn::GetAtt` `AccountName` 输出，`DBClusterId` 使用与账号一致的集群 ID 引用，让绑定在账号之后创建。账号字段与输出限制见[创建数据库账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)。
- 集群或资源组同栈创建：`DBClusterId` 引用可返回集群 ID 的集群资源输出；资源组资源类型与可用输出不在本页范围，先查官方 schema，再引用其可返回资源组名称的表达式。没有匹配输出时不要虚构属性。
- 账号被替换或账号名变更后，同步核对绑定中的 `AccountName` 或其引用，避免绑定仍指向旧账号；账号名变更对登录身份、授权与连接的影响见[账号变更专题](knowledge://clouds/aliyun/products/adb/adb-account-change.md)。

## 排查与查证顺序

1. 先确认业务需要账号与资源组的关联，而不是仅创建登录账号；无该需求不添加绑定。
2. 核对目标集群形态与 `ALIYUN::ADBLake::ResourceGroupAccountBinding` 官方定义，不凭产品总览扩大适用范围。
3. 核对集群、资源组、账号三个前置对象与输入绑定。出现输入参数错误时，逐项检查本资源的 `AccountName`、`DBClusterId`、`GroupName` 是否引用调用方点名参数或已核实输出，警惕误用另一资源的输入；再确认参数定义未超出点名范围，「必填」以不写 `Default` 表达，不补 `Required: true`。
4. 出现类型或输出错误时，先查该资源官方 schema 的必填字段和返回属性；不要用账号资源、集群资源的输出清单类比，也不要为只读查询虚构创建资源才有的属性。
5. 权限不足或负载隔离表现不符合预期时，分别查账号权限文档与资源组管理文档；本绑定只表达关联，不是授权或资源组配置资源。

主要查证入口：[资源组账号绑定 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroupaccountbinding)、[湖仓版账号 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)、[AnalyticDB 产品文档](https://help.aliyun.com/zh/analyticdb/)。

本页只支撑离线选型、前置核对与字段边界判断，不宣称云端库存、授权、绑定结果或负载隔离效果已验证。
