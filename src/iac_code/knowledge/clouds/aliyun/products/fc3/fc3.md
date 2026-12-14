# 函数计算 FC ROS 产品参考

函数计算（Function Compute，FC）是事件驱动的全托管计算服务：上传代码后由平台准备计算资源并按请求弹性执行，提供日志查询、性能监控与报警（[什么是函数计算](https://help.aliyun.com/zh/functioncompute/what-is-function-compute)）。本页是用 ROS 原生模板（`ROSTemplateFormatVersion: 2015-09-01`）编排函数计算资源的产品入口，覆盖 FC 3.0 与 FC 2.0；具体配置判断拆分到同目录专题按需阅读。

## 核心选型：先分资源族

FC 3.0 与 FC 2.0 的 ROS Schema 不同，属性名、嵌套层级与 `Fn::GetAtt` 输出不可跨族混用，也不能凭 FC API/SDK 参数互推 ROS 属性。先按资源组织形态选择资源族，再核对官方 Schema；已有资源与随栈创建分别选择对应资源，避免把事件入口、主动调用、数据查询或域名管理混用。

- **FC 3.0（`ALIYUN::FC3::*`）**：函数是顶层资源，没有服务层；代码、执行角色、网络与日志等配置直接写在函数上。持续事件入口用 Trigger，部署期主动调用用 FunctionInvoker，调用来源限制用 VpcBinding，自有已备案域名的 Web 入口用 CustomDomain。
- **FC 2.0（`ALIYUN::FC::*`、`DATASOURCE::FC::*`）**：按“服务—函数”组织，函数必须从属于 Service；授权、日志、网络等共享配置写在服务级，别名挂在服务下，服务下所有函数共享。

字段核对顺序：类型名、必填项、是否允许更新与 `Fn::GetAtt` 输出先查官方 Schema；本页专题已核实的约束可直接使用，未核对的必填/可选集合不凭记忆或控制台印象补齐；仍有缺口再用 `GetResourceType` 补齐，嵌套字段（如 `TriggerConfig`）另查 FC API 结构，FC3 查询需显式提供 API 版本。联网抓取或元数据查询失败属环境问题：先短等重试一次，仍失败时不据此判定缺失或不支持；以已核实约束定稿并标出未确认项，不改用别族或臆造字段。

## 资源用途与依赖

### ALIYUN::FC3::Function（FC 3.0 函数）

函数本体，承载代码来源（如 OSS ZIP 包）、运行时、执行角色、`VpcConfig` 与公网出站开关；可复用已有 OSS Bucket、RAM 角色与 VPC，也可随栈新建，代码包 Bucket 须与函数同地域。必填项、规格、代码来源与授权判断见[部署 FC3 函数](knowledge://clouds/aliyun/products/fc3/deploy-fc3-function.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-function)。

### ALIYUN::FC3::CustomDomain（FC 3.0 自定义域名）

把已在阿里云备案或接入备案的自有域名作为 FC 3.0 函数 Web 入口，并按路径转发到指定函数、版本或别名；目标函数须已存在或同栈新建。域名本身不可更新；协议、认证、证书、路由、TLS 与 WAF 的可更新边界、替换规划与保留规则见[管理 FC3 自定义域名 Web 入口](knowledge://clouds/aliyun/products/fc3/manage-fc3-custom-domain.md)。部分更新只改被请求字段，未请求的资源、参数、输出与既有配置原样保留，不在栈内重建函数与触发器。完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-customdomain)。

### ALIYUN::FC3::FunctionInvoker（FC 3.0 部署期主动调用）

资源栈创建或更新时主动执行一次 FC 3.0 函数，适合初始化、数据迁移等部署期动作；持续事件入口用 Trigger。目标函数须已存在：复用既有函数时函数名用 `Ref`，同栈函数用 `Fn::GetAtt` 取 `FunctionName`。创建时不指定 `ExecuteVersion` 不调用；更新时仅该值变化且为整数才再次调用；失败门禁、异步等待与结果判读见[部署期主动调用 FC3 函数](knowledge://clouds/aliyun/products/fc3/deploy-time-invoke-fc3-function.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-functioninvoker)。

### ALIYUN::FC3::Trigger（FC 3.0 触发器）

函数的事件入口，通过 `Properties.FunctionName` 关联目标函数，生命周期相互独立；为既有函数添加入口时只声明 Trigger，不在栈内重建函数。`TriggerType` 必须与 `TriggerConfig` 内容配套，内外层字段命名与配置格式见[为 FC3 函数接入事件触发器](knowledge://clouds/aliyun/products/fc3/attach-fc3-trigger.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-trigger)。

### ALIYUN::FC3::VpcBinding（FC 3.0 VPC 绑定）

按函数声明的独立资源，用于限定函数调用来源，承接 FC 2.0 服务级 `VpcBindings`；不是函数属性，也不能替代函数 `VpcConfig` 的出方向网络能力。`FunctionName` 必填，与 `VpcId` 均不允许更新，更换目标须按替换规划。保护写法、替换处置与输出核对见[为 FC3 函数绑定 VPC 调用来源](knowledge://clouds/aliyun/products/fc3/bind-fc3-function-vpc.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-vpcbinding)。

### ALIYUN::FC::Service（FC 2.0 服务）

FC 2.0 的管理与共享配置单元，`ServiceName` 必填，函数与别名数据源都靠它关联服务。授权、日志、NAS、VPC、公网访问等服务级配置在此声明并由服务下函数共享；删除行为与调用限制见[使用 FC 2.0 服务与查询别名](knowledge://clouds/aliyun/products/fc3/use-fc2-service-and-aliases.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-service#concept-186414)。

### ALIYUN::FC::Function（FC 2.0 函数）

在指定服务下创建函数，不能脱离服务独立存在：`ServiceName`、`FunctionName`、`Handler`、`Runtime` 必填，前两者创建后不可修改。复用已有服务时服务名用 `Ref` 传入，同栈创建服务时用 `Fn::GetAtt` 取服务资源的 `ServiceName`；网络、日志、授权在服务级配置。命名、代码来源与规格约束见[使用 FC 2.0 服务与查询别名](knowledge://clouds/aliyun/products/fc3/use-fc2-service-and-aliases.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-function)。

### DATASOURCE::FC::Aliases（查询服务别名）

只读数据源，查询指定 FC 2.0 服务下已有别名，不创建或修改资源；目标服务须在部署时已存在，可用 `Prefix` 过滤，`RefreshOptions` 控制栈更新时的刷新策略。输出 `AliasNames`、`Aliases`，适合引用既有别名而不接管其生命周期。查询条件与输出详情见[使用 FC 2.0 服务与查询别名](knowledge://clouds/aliyun/products/fc3/use-fc2-service-and-aliases.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-aliases#concept-2c05bf4)。

## 复用已有资源还是随栈创建

- 只需读取既有资源的信息（如服务别名）→ 用 `DATASOURCE::*` 数据源，不为此声明管理资源。
- 需要由栈新建或配置资源（如 VPC 绑定、部署期调用、自定义域名）→ 用对应 `ALIYUN::*` 管理资源；数据源只读，不能承接创建或配置变更。
- 为既有 FC3 函数补充事件入口、部署期调用、调用来源限制或自定义域名 → 只声明对应管理资源，不重建函数与触发器；函数名按复用/同栈用 `Ref` 或 `Fn::GetAtt`。
- 管理既有 FC3 函数的自有域名入口 → 只声明 CustomDomain；部分更新按专题保留未请求内容。
- 需要全新的函数、服务或角色 → 随栈创建对应资源，下游引用上游输出而非硬编码 ID。

## 关键边界

模板生成与离线核对不等于部署验证：PassRole 与 ENI 授权、交换机剩余可用地址、网络可达性、函数运行时健康、主动调用结果、域名备案与 DNS/证书/WAF 生效条件须在目标账号核实。触发器与自定义域名只声明入口，实际调用权限和用户代码行为仍由部署方验证。
