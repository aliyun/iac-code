# 函数计算 FC ROS 产品参考

函数计算（Function Compute，FC）是事件驱动的全托管计算服务：无需管理服务器等基础设施，上传代码后由平台自动准备计算资源并弹性运行，提供日志查询、性能监控与报警（[什么是函数计算](https://help.aliyun.com/zh/functioncompute/what-is-function-compute)）。本页是用 ROS 原生模板（`ROSTemplateFormatVersion: 2015-09-01`）编排函数计算资源的产品入口，覆盖 FC 3.0 与 FC 2.0；具体配置判断拆分在同目录专题按需阅读。

## 核心选型：先分资源族

FC 3.0 与 FC 2.0 在 ROS 中是两套 Schema 不同的资源族，属性名、嵌套层级与输出属性不可跨族混用，也不得凭 FC API/SDK 参数互推 ROS 属性。先按目标资源组织形态选择资源族并核对官方 Schema；已有资源与随栈创建分别选择对应资源，避免把事件入口、主动调用或数据查询混用。

- **FC 3.0（`ALIYUN::FC3::*`）**：函数是顶层资源，没有服务层；代码、执行角色、网络与日志等配置直接写在函数上，事件入口由独立的触发器资源声明，部署期主动调用由 `ALIYUN::FC3::FunctionInvoker` 声明。
- **FC 2.0（`ALIYUN::FC::*`、`DATASOURCE::FC::*`）**：按“服务—函数”组织，函数必须从属于服务（`ALIYUN::FC::Service`），别名挂在服务下；授权、日志、网络等共享配置写在服务级，服务下所有函数共享。

字段核对顺序：类型名、必填项、是否允许更新与 `Fn::GetAtt` 输出以本页和专题已核对约束为准；未覆盖字段先查官方 Schema，仍有缺口再用 `GetResourceType` 补齐，`TriggerConfig` 内部字段查 FC API 结构。联网抓取或元数据查询失败属环境问题：不反复重试，也不据此判定字段缺失或产品不支持；以已核对约束定稿并标出未确认项，不改用别族或臆造字段。

## 资源用途与依赖

### ALIYUN::FC3::Function（FC 3.0 函数）

函数本体，承载代码来源（如 OSS ZIP 包）、运行时、执行角色 `Role`、`VpcConfig` 与公网出站开关 `InternetAccess`。生命周期独立：可引用已有 OSS Bucket、RAM 角色与 VPC，也可随栈新建；代码包 Bucket 须与函数同地域。必填项、规格与授权判断见[部署 FC3 函数](knowledge://clouds/aliyun/products/fc3/deploy-fc3-function.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-function)。

### ALIYUN::FC3::FunctionInvoker（FC 3.0 部署期主动调用）

资源栈创建或更新时主动执行一次 FC 3.0 函数，适合初始化、数据迁移等部署期动作；持续事件入口用 `ALIYUN::FC3::Trigger`。`FunctionName` 必填且目标函数须已存在：复用既有函数只声明本资源并用 `Ref` 传入函数名，同栈函数用 `Fn::GetAtt` 取 `FunctionName`。创建时不指定 `ExecuteVersion` 不调用；更新时仅该值变化且新值为整数才再次调用，只改 `Event` 不触发。默认 `Async`、`CheckError` 均为 `false`；要求失败阻断部署时必须显式 `CheckError: true`，异步另设 `CheckAsyncInvocation.Enabled: true` 才等待并检查。结果用 `Fn::GetAtt` 读取 `ResultType`、`Result`。触发条件、失败门禁、版本、输入参数化与复用保护见[部署期主动调用 FC3 函数](knowledge://clouds/aliyun/products/fc3/deploy-time-invoke-fc3-function.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-functioninvoker)。

### ALIYUN::FC3::Trigger（FC 3.0 触发器）

函数的事件入口，通过 `Properties.FunctionName` 关联目标函数，与函数生命周期相互独立。目标函数须已存在：为已有函数添加入口时只声明 Trigger，函数名用参数 `Ref` 传入；为同栈新建函数添加入口时用 `Fn::GetAtt` 取函数资源的 `FunctionName`。`TriggerType` 必须与 `TriggerConfig` 内容配套。接法与配置格式见[为 FC3 函数接入事件触发器](knowledge://clouds/aliyun/products/fc3/attach-fc3-trigger.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-trigger)。

### ALIYUN::FC3::VpcBinding（FC 3.0 VPC 绑定）

按函数声明的独立资源，用于创建 VPC 绑定，承接 FC 2.0 服务级 `VpcBindings` 对直接调用来源的限制。既有事件触发器的调用不受该绑定影响。函数的 `VpcConfig` 只负责出方向访问 VPC 内资源。`FunctionName` 必填、`VpcId` 可选且均不允许更新，更换目标须按替换规划。保护写法、替换处置与输出核对见[为 FC3 函数绑定 VPC 调用来源](knowledge://clouds/aliyun/products/fc3/bind-fc3-function-vpc.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-vpcbinding)。

### ALIYUN::FC::Service（FC 2.0 服务）

FC 2.0 的管理与共享配置单元，函数与别名数据源都靠 `ServiceName` 关联它。`ServiceName` 必填；`Role`、`LogConfig`、`NasConfig`、`VpcConfig`、`InternetAccess` 等服务级配置在此声明并由服务下函数共享。删除行为（`DeletionForce`）与调用限制（`VpcBindings`）见[使用 FC 2.0 服务与查询别名](knowledge://clouds/aliyun/products/fc3/use-fc2-service-and-aliases.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-service#concept-186414)。

### ALIYUN::FC::Function（FC 2.0 函数）

在指定服务下创建函数，不能脱离服务独立存在：`ServiceName`、`FunctionName`、`Handler`、`Runtime` 必填，`ServiceName` 与 `FunctionName` 创建后不可修改。复用已有服务时服务名用参数 `Ref` 传入，同栈创建服务时用 `Fn::GetAtt` 取服务资源的 `ServiceName`；网络、日志、授权在服务级配置。命名、代码来源与规格约束见[使用 FC 2.0 服务与查询别名](knowledge://clouds/aliyun/products/fc3/use-fc2-service-and-aliases.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-function)。

### DATASOURCE::FC::Aliases（查询服务别名）

只读数据源，查询指定 FC 2.0 服务下已有别名，不创建或修改资源：`ServiceName` 必填且目标服务须在部署时已存在，可用 `Prefix` 过滤，`RefreshOptions` 控制栈更新时的刷新策略。输出 `AliasNames`、`Aliases`，适合引用既有别名而不接管其生命周期。查询条件与输出详情见[使用 FC 2.0 服务与查询别名](knowledge://clouds/aliyun/products/fc3/use-fc2-service-and-aliases.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-aliases#concept-2c05bf4)。

## 复用已有资源还是随栈创建

- 只需读取既有资源的信息（如服务别名）→ 用 `DATASOURCE::*` 数据源，不为此声明管理资源。
- 需要由栈新建或配置资源（如 VPC 绑定、部署期调用）→ 必须用对应 `ALIYUN::*` 管理资源；数据源只读，不能承接创建或配置变更。
- 为已有 FC3 函数添加事件入口 → 只声明 Trigger，函数名由参数传入，不在栈内重建函数。
- 部署期执行既有 FC3 函数初始化或迁移 → 只声明 `ALIYUN::FC3::FunctionInvoker`，不重建函数与触发器，见[主动调用专题](knowledge://clouds/aliyun/products/fc3/deploy-time-invoke-fc3-function.md)。
- 为已有 FC3 函数限定直接调用来源（承接 FC 2.0 服务级 `VpcBindings`）→ 声明 `ALIYUN::FC3::VpcBinding` 并经参数传入函数名。若需求限制所有调用入口，还须单独核对已有触发器，见[绑定专题](knowledge://clouds/aliyun/products/fc3/bind-fc3-function-vpc.md)。
- 需要全新的函数、服务或角色 → 用对应 `ALIYUN::*` 资源随栈创建，下游资源引用上游输出而非硬编码 ID。

## 关键边界

模板生成与离线核对不等于部署验证：PassRole 与 ENI 授权、交换机剩余可用地址、网络可达性、函数运行时健康与主动调用结果需在目标账号核实。触发器只声明事件入口，实际调用权限与用户代码行为由部署方验证。
