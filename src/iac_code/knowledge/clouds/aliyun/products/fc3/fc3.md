# 函数计算 FC ROS 产品参考

函数计算（Function Compute，FC）是事件驱动的全托管计算服务：无需管理服务器等基础设施，编写并上传代码后由平台自动准备计算资源，以弹性、可靠的方式运行，并提供日志查询、性能监控与报警（[什么是函数计算](https://help.aliyun.com/zh/functioncompute/what-is-function-compute)）。本页是用 ROS 原生模板（`ROSTemplateFormatVersion: 2015-09-01`）编排函数计算资源的产品入口，覆盖 FC 3.0 与 FC 2.0 两代资源；具体配置判断拆分在同目录专题中按需阅读。

## 核心选型：先分资源族

FC 3.0 与 FC 2.0 在 ROS 中是两套 Schema 不同的资源族，属性名、嵌套层级与输出属性不可跨族混用，也不得凭 FC API/SDK 参数互推 ROS 属性。任务明确指定资源类型或版本时逐字采用；未指定时按目标资源的组织形态选择，并核对该族官方 Schema。

- **FC 3.0（`ALIYUN::FC3::*`）**：函数是顶层资源，没有服务层；代码、执行角色、网络与日志等配置直接写在函数上，事件入口由独立的触发器资源声明。
- **FC 2.0（`ALIYUN::FC::*`、`DATASOURCE::FC::*`）**：按“服务—函数”组织，函数必须从属于服务（`ALIYUN::FC::Service`），别名挂在服务下；授权、日志、网络等共享配置写在服务级，服务下所有函数共享。

本页与专题未列出的字段，先查对应官方 ROS Schema 再写入模板；`TriggerConfig` 内部的 FC API 字段查 FC API 结构文档。无法确认时明确说明未确认项，不臆造字段或取值。

## 资源用途与依赖

### ALIYUN::FC3::Function（FC 3.0 函数）

函数本体，承载代码来源（如 OSS ZIP 包）、运行时、执行角色 `Role`、`VpcConfig` 与公网出站开关 `InternetAccess`。生命周期独立：可引用已有 OSS Bucket、RAM 角色与 VPC，也可随栈新建；代码包 Bucket 须与函数同地域。必填项、规格与授权判断见[部署 FC3 函数](knowledge://clouds/aliyun/products/fc3/deploy-fc3-function.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-function)。

### ALIYUN::FC3::Trigger（FC 3.0 触发器）

函数的事件入口，通过 `Properties.FunctionName` 关联目标函数，与函数生命周期相互独立。目标函数须已存在：为已有函数添加入口时只声明 Trigger，函数名用参数 `Ref` 传入；为同栈新建函数添加入口时用 `Fn::GetAtt` 取函数资源的 `FunctionName`。`TriggerType` 必须与 `TriggerConfig` 内容配套。接法与配置格式见[为 FC3 函数接入事件触发器](knowledge://clouds/aliyun/products/fc3/attach-fc3-trigger.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-trigger)。

### ALIYUN::FC::Service（FC 2.0 服务）

FC 2.0 的管理与共享配置单元，函数与别名数据源都靠 `ServiceName` 关联它。`ServiceName` 必填（1~128 字符）；`Role`、`LogConfig`、`NasConfig`、`VpcConfig`、`InternetAccess` 等服务级配置在此声明，服务下所有函数共享。删除行为（`DeletionForce`）与调用限制（`VpcBindings`）等条件见[使用 FC 2.0 服务与查询别名](knowledge://clouds/aliyun/products/fc3/use-fc2-service-and-aliases.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-service#concept-186414)。

### ALIYUN::FC::Function（FC 2.0 函数）

在指定服务下创建函数，不能脱离服务独立存在：`ServiceName`、`FunctionName`、`Handler`、`Runtime` 必填，`ServiceName` 与 `FunctionName` 创建后不可修改。依赖服务先存在：复用已有服务时服务名用参数 `Ref` 传入，同栈创建服务时用 `Fn::GetAtt` 取服务资源的 `ServiceName`。网络、日志、授权不在函数上配置，而在所属服务上。命名、代码来源与规格约束见[使用 FC 2.0 服务与查询别名](knowledge://clouds/aliyun/products/fc3/use-fc2-service-and-aliases.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-function)。

### DATASOURCE::FC::Aliases（查询服务别名）

只读数据源，查询指定 FC 2.0 服务下已有别名，不创建或修改资源：`ServiceName` 必填且目标服务须在部署时已存在，可用 `Prefix` 按前缀过滤，`RefreshOptions` 控制栈更新时的刷新策略。输出 `AliasNames`、`Aliases`，适合在模板中引用既有别名而不接管其生命周期。查询条件与输出详情见[使用 FC 2.0 服务与查询别名](knowledge://clouds/aliyun/products/fc3/use-fc2-service-and-aliases.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-aliases#concept-2c05bf4)。

## 复用已有资源还是随栈创建

- 只需读取既有资源的信息（如服务别名）→ 用 `DATASOURCE::*` 数据源，不为此声明管理资源。
- 为已有 FC3 函数添加触发器 → 只声明 Trigger，函数名由参数传入，不在栈内重建函数。
- 需要全新的函数、服务或角色 → 用对应 `ALIYUN::*` 资源随栈创建，下游资源引用上游输出而非硬编码 ID。

各场景的引用写法与条件必填项见上述对应专题。

## 关键边界

模板编写与离线核对不等于部署验证：PassRole 与 ENI 授权、交换机剩余可用地址、网络可达性与运行时健康需在目标账号部署时核实。触发器只声明事件入口，实际调用权限与用户代码行为由部署方验证。
