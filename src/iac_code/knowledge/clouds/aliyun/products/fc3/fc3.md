# 函数计算 FC ROS 产品参考

函数计算（Function Compute，FC）是事件驱动的全托管计算服务：上传代码后由平台准备计算资源并按请求弹性执行，提供日志查询、性能监控与报警（[什么是函数计算](https://help.aliyun.com/zh/functioncompute/what-is-function-compute)）。本页是 FC 3.0 与 FC 2.0 的 ROS 编排入口，细节见同目录专题。

## 核心选型：先分资源族

FC 3.0 与 FC 2.0 的 ROS Schema 不同，属性名、嵌套层级与 `Fn::GetAtt` 输出不可跨族混用，也不凭 FC API/SDK 参数互推。先按组织形态定资源族，再核对官方 Schema，避免混用事件入口、主动调用、数据查询与域名管理。

- **FC 3.0（`ALIYUN::FC3::*`）**：函数是顶层资源，没有服务层；代码、执行角色、网络与日志配置直接写在函数上。
- **FC 2.0（`ALIYUN::FC::*`、`DATASOURCE::FC::*`）**：按“服务—函数”组织，函数必须从属于 Service；授权、日志、网络等共享配置写在服务级，服务下所有函数共享。

需求只写产品名“FC”未写 3.0/FC3 时按 `ALIYUN::FC::*` 的服务—函数形态核对必填与绑定；明确 FC 3.0、顶层函数或无服务层才用 `ALIYUN::FC3::*`。目录名 `fc3`、版本新旧与必填项多少都不是选族依据；两族判定与必填差异见[排查 FC 2.0 触发器配置](knowledge://clouds/aliyun/products/fc3/troubleshoot-fc2-trigger.md)。

## 资源用途与依赖

### ALIYUN::FC3::Function（FC 3.0 函数）

函数本体，承载代码来源、运行时、执行角色、`VpcConfig` 与公网出站开关；可复用已有 OSS Bucket、RAM 角色与 VPC 或随栈新建，代码包 Bucket 须与函数同地域。必填项、规格与授权见[部署 FC3 函数](knowledge://clouds/aliyun/products/fc3/deploy-fc3-function.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-function)。

### ALIYUN::FC3::CustomDomain（FC 3.0 自定义域名）

把已在阿里云备案或接入备案的自有域名作为 FC 3.0 函数 Web 入口，按路径转发到函数、版本或别名；目标函数须已存在或同栈新建。域名本身不可更新；协议、认证、证书、路由、TLS 与 WAF 的可更新边界、替换与部分更新保留规则见[管理 FC3 自定义域名 Web 入口](knowledge://clouds/aliyun/products/fc3/manage-fc3-custom-domain.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-customdomain)。

### ALIYUN::FC3::FunctionInvoker（FC 3.0 部署期主动调用）

栈创建或更新时主动执行一次 FC 3.0 函数，适合初始化、数据迁移等部署期动作；持续事件入口用 Trigger。目标函数须已存在：复用用 `Ref`，同栈用 `Fn::GetAtt` 取 `FunctionName`。创建时不指定 `ExecuteVersion` 不调用；更新时仅该值变化且为整数才再次调用；失败门禁与结果判读见[部署期主动调用 FC3 函数](knowledge://clouds/aliyun/products/fc3/deploy-time-invoke-fc3-function.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-functioninvoker)。

### ALIYUN::FC3::Trigger（FC 3.0 触发器）

函数的事件入口，通过 `Properties.FunctionName` 关联目标函数，生命周期独立；为既有函数添加入口只声明 Trigger，不重建函数。`TriggerType` 须与 `TriggerConfig` 配套，内外层命名与配置格式见[为 FC3 函数接入事件触发器](knowledge://clouds/aliyun/products/fc3/attach-fc3-trigger.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-trigger)。

### ALIYUN::FC3::VpcBinding（FC 3.0 VPC 绑定）

按函数声明的独立资源，限定函数调用来源，承接 FC 2.0 服务级 `VpcBindings`；不是函数属性，也不能替代函数 `VpcConfig` 的出方向网络。`FunctionName` 必填，与 `VpcId` 均不可更新，更换目标按替换规划。保护与替换处置见[为 FC3 函数绑定 VPC 调用来源](knowledge://clouds/aliyun/products/fc3/bind-fc3-function-vpc.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-vpcbinding)。

### ALIYUN::FC::Service（FC 2.0 服务）

FC 2.0 的管理与共享配置单元，`ServiceName` 必填，函数与别名数据源靠它关联服务。授权、日志、NAS、VPC、公网访问等服务级配置在此共享；删除行为与调用限制见[使用 FC 2.0 服务与查询别名](knowledge://clouds/aliyun/products/fc3/use-fc2-service-and-aliases.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-service#concept-186414)。

### ALIYUN::FC::Function（FC 2.0 函数）

在指定服务下创建函数，不能脱离服务：`ServiceName`、`FunctionName`、`Handler`、`Runtime` 必填，前两者创建后不可修改。复用服务用 `Ref`，同栈服务用 `Fn::GetAtt` 取 `ServiceName`。命名、代码来源与规格见[使用 FC 2.0 服务与查询别名](knowledge://clouds/aliyun/products/fc3/use-fc2-service-and-aliases.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-function)。

### ALIYUN::FC::Trigger（FC 2.0 触发器）

既有 FC 2.0 服务下函数的事件入口，由栈创建或配置，非只读查询；五项必填含 `ServiceName`、`FunctionName`，二者关联已存在或同栈创建的服务与函数，复用二者时只声明本资源、不重建服务与函数。`InvocationRole`、`SourceArn` 按类型条件必填：定时与 HTTP 无需、官方所列其他类型必填；HTTP 只能随函数创建且与其他类型互斥；`TriggerType`、`SourceArn` 等不可更新。命名、绑定与更新排查见[排查 FC 2.0 触发器配置](knowledge://clouds/aliyun/products/fc3/troubleshoot-fc2-trigger.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-trigger)。

### DATASOURCE::FC::Aliases（查询服务别名）

只读数据源，查询指定 FC 2.0 服务下的别名，不创建或修改；目标服务须已存在，`Prefix` 过滤，`RefreshOptions` 控制栈更新刷新。输出 `AliasNames`、`Aliases`。详情见[使用 FC 2.0 服务与查询别名](knowledge://clouds/aliyun/products/fc3/use-fc2-service-and-aliases.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-aliases#concept-2c05bf4)。

### DATASOURCE::FC::Services（按前缀查询服务列表）

只读数据源，按 `Prefix` 查询既有 FC 2.0 服务，不创建、不修改、不接管；FC 3.0 无服务层，不适用。`Prefix` 可选，要求服务名以其开头；`RefreshOptions` 默认 `Never`（栈更新不重查），需每次更新刷新显式设 `Always`。输出 `ServiceNames` 名称列表与 `Services` 配置详情。输入绑定、空结果、列表过期与输出选用见[按前缀查询 FC 2.0 服务列表](knowledge://clouds/aliyun/products/fc3/query-fc2-services-list.md)，完整定义见[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-services#concept-2f94fd6)。

## 复用已有资源还是随栈创建

- 只读取既有资源信息（服务列表、别名）→ 用 `DATASOURCE::*`，不为此声明管理资源；要新建或配置 → 用对应 `ALIYUN::*`，数据源只读，不能承接创建或配置变更。
- 为既有函数补充事件入口、部署期调用、调用来源限制或域名 → 只声明对应管理资源，不重建函数、服务与触发器；名称按复用/同栈用 `Ref` 或 `Fn::GetAtt`，域名部分更新按专题保留未请求内容。
- 新建函数、服务或角色 → 随栈创建，下游引用上游输出而非硬编码 ID。

## 关键边界

模板生成与离线核对不等于部署验证：PassRole 与 ENI 授权、交换机可用地址、网络可达性、运行时健康、主动调用结果、域名备案与 DNS/证书/WAF 生效须在目标账号核实；触发器与自定义域名只声明入口，实际调用权限与用户代码行为由部署方验证。
