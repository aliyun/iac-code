# 函数计算 FC（FC3）ROS 参考

函数计算（Function Compute，FC）是事件驱动的全托管 Serverless 计算服务：代码由 HTTP 请求、定时器、消息队列、对象存储事件等触发执行（[什么是函数计算](https://help.aliyun.com/zh/functioncompute/what-is-function-compute)）。FC 3.0 移除服务（Service）概念，函数成为一级实体，执行角色、日志、VPC 网络与公网出站直接配置在函数上；触发器与各类配置是独立生命周期的资源，通过 `FunctionName` 附着到函数，可分别声明、更新和删除（[FC 3.0 与 2.0 版本差异](https://help.aliyun.com/zh/functioncompute/feature-updates-in-function-compute-3)）。

## 核心选型

- 两套体系不可混用：FC 3.0 用 `ALIYUN::FC3::*`，函数直接作为顶层资源；旧版 FC 2.0 用 `ALIYUN::FC::*`，`ALIYUN::FC::Function` 必须从属于 `ALIYUN::FC::Service`，共享配置在服务层。按业务明确指定的类型生成，属性结构与返回值不得跨体系套用，也不要因本页名为 FC3 而改换类型或在 FC3 模板中声明 Service。
- 随栈新建还是复用已有：新建函数声明 `ALIYUN::FC3::Function`，其他资源用 `Fn::GetAtt` 取其 `FunctionName`；复用账号中已有函数时不声明 Function 资源，函数名由参数传入并 `Ref` 引用，只声明挂接的触发器或配置资源，不要虚构函数。旧版服务、函数与别名同理，已有对象由参数定位。
- 三种“并发/预留”概念不同：`ConcurrencyConfig` 预留的是账号并发额度；`ProvisionConfig` 管理常驻的预留实例（消除冷启动）；函数属性 `InstanceConcurrency` 是单实例可同时处理的请求数。
- 只读取账号现状用 `DATASOURCE::*` 数据源，不创建、修改云资源，也不要为查询顺带声明管理资源；`DATASOURCE::FC` 命名空间的 `Services`、`Functions`、`Aliases`、`Triggers` 查旧版体系的服务、函数、别名或触发器列表，`CustomDomains` 查自定义域名列表；FC3 函数级对象不套用前四类。
- 资源是否存在、权限、配额、网络可达性、代码行为与部署结果属账号侧事实，模板生成与离线校验不能证明，需由部署方在目标账号核实。

## 按要做的事选资源

### 函数与运行环境
- `ALIYUN::FC3::Function`：函数本体（代码、运行时、执行角色、日志、VPC）；代码来源 `Code` 与 `CustomContainerConfig` 二选一。见[创建与配置函数](knowledge://clouds/aliyun/products/fc3/function.md)。
- `ALIYUN::FC::Function`：旧版函数，必须从属 Service，字段不得套用 FC3 写法。见[旧版服务、函数与版本](knowledge://clouds/aliyun/products/fc3/legacy-fc.md)。
- `ALIYUN::FC::Service`：旧版函数与服务级公共配置（日志、NAS、VPC 等）的容器，仅 FC 2.0 体系存在，FC3 无对应资源。见[旧版服务、函数与版本](knowledge://clouds/aliyun/products/fc3/legacy-fc.md)。
- `ALIYUN::FC::Layer` / `ALIYUN::FC3::LayerVersion`：把公共依赖打包成层供函数复用；旧版层独立声明、创建层不需要 Service，FC3 用层版本类型，两套字段不可混用。见[层与依赖复用](knowledge://clouds/aliyun/products/fc3/fc-layer.md)。

### 事件入口与调用行为
- `ALIYUN::FC3::Trigger`：定时、HTTP、OSS 等事件入口，按 `FunctionName` 附着，与函数生命周期独立。见[配置事件触发器](knowledge://clouds/aliyun/products/fc3/trigger.md)。
- `ALIYUN::FC::Trigger`：旧版触发器，按 `ServiceName`+`FunctionName` 定位函数；按事件源在 `oss`、`log`、`tablestore`、`timer`、`mns_topic`、`cdn_events`、`http` 中选 `TriggerType`，`timer`/`http` 无需 `InvocationRole` 与 `SourceArn`，其余类型两者必填；`http` 仅随函数创建且不与其他类型并存。见[旧版事件触发器](knowledge://clouds/aliyun/products/fc3/legacy-fc-trigger.md)。
- `ALIYUN::FC3::AsyncInvokeConfig`：异步调用行为（任务模式、事件存活时间、重试、成功/失败目标），不改动函数本体。见[异步调用配置](knowledge://clouds/aliyun/products/fc3/asyncinvokeconfig.md)。
- `ALIYUN::FC3::FunctionInvoker`：栈创建/更新时主动调用函数（初始化类动作），不是长期事件入口。见[域名、版本发布与部署期调用](knowledge://clouds/aliyun/products/fc3/fc3-extensions.md)。

### 并发额度与预留实例
- `ALIYUN::FC3::ConcurrencyConfig`：为函数预留账号并发额度（不是预留实例）。见[预留并发配置](knowledge://clouds/aliyun/products/fc3/concurrencyconfig.md)。
- `ALIYUN::FC3::ProvisionConfig`：预留实例与定时/指标追踪弹性策略，消除冷启动；按 `FunctionName` 定位，可选 `Qualifier` 指定别名。
- `ALIYUN::FC::ProvisionConfig`：旧版预留配置，按 `ServiceName`+`FunctionName`+`Qualifier` 三元组定位已有对象。两者见[预留实例配置](knowledge://clouds/aliyun/products/fc3/provisionconfig.md)。

### 版本发布与只读查询
- `ALIYUN::FC3::FunctionVersion`：为 FC3 函数发布版本，见[域名、版本发布与部署期调用](knowledge://clouds/aliyun/products/fc3/fc3-extensions.md)；`ALIYUN::FC::Version`：为旧版服务发布版本（`ServiceName` 定位），见[旧版服务、函数与版本](knowledge://clouds/aliyun/products/fc3/legacy-fc.md)。两套字段与返回值不可混用。
- `DATASOURCE::FC::Aliases`：只读查询已有旧版服务下的别名列表，服务已存在且不在本栈创建时使用。见[服务别名查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-aliases.md)。
- `DATASOURCE::FC::CustomDomains`：只读查询已有自定义域名列表，可选 `Prefix` 筛选；取名称用 `DomainNames`，需协议、证书、路由等详情用 `CustomDomains`，不在本栈创建或修改域名。见[自定义域名列表查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-customdomains.md)。
- `DATASOURCE::FC::Functions`：只读查询旧版指定服务下已有函数列表；必填 `ServiceName`，可选 `Qualifier`、`Prefix`、`RefreshOptions`。见[函数列表查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-functions.md)。
- `DATASOURCE::FC::Services`：只读查询已有旧版服务列表，可选 `Prefix`。见[服务列表查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-services.md)。
- `DATASOURCE::FC::Triggers`：只读查询旧版指定服务与函数下已有触发器列表，适用于触发器不在本栈创建或修改的场景；FC3 无服务层级，不套用。定位字段、前缀与刷新策略、输出选择见[触发器列表查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-triggers.md)。

### 域名与访问控制
- `ALIYUN::FC3::CustomDomain`：自定义域名（路由、证书），以自有域名对外提供服务时使用；`ALIYUN::FC3::VpcBinding`：为函数创建 VPC 绑定，与函数自身访问 VPC 的 `VpcConfig` 方向不同。见[域名、版本发布与部署期调用](knowledge://clouds/aliyun/products/fc3/fc3-extensions.md)。

## 关键操作判断

- 字段查证顺序：先读本入口与专题；未覆盖或存疑的查官方 ROS 类型页，或按完整类型名查 API 元数据。ROS 层级、必填性与返回值以类型页为准；未展开对象查 FC API 结构文档，FC 3.0 接口指定 API 版本 `2023-03-30`，两类文档不可替代。
- 区分错误性质：元数据 “temporarily unavailable”、域名解析失败属瞬时故障，不代表类型不存在，稍候原样重试一次；仍失败则如实报告临时不可用并改用已核对离线知识，不要反复重试或断言类型不受支持。类型名/字段拼写、缺版本或查询参数错误先修正；必需字段无法确认时标注未确认，不猜测取值或层级。
- 触发器与配置资源只声明入口或策略；账号侧事实与核实边界见核心选型。完整类型清单见 [FC3 资源索引](https://help.aliyun.com/zh/ros/fc3-resources)与[资源类型索引](https://help.aliyun.com/zh/ros/developer-reference/list-of-resource-types-by-service)。
