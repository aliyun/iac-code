# 函数计算 FC（FC3）ROS 参考

函数计算（Function Compute，FC）是事件驱动的全托管 Serverless 计算服务：代码由 HTTP 请求、定时器、消息队列、对象存储事件等触发执行（[什么是函数计算](https://help.aliyun.com/zh/functioncompute/what-is-function-compute)）。FC 3.0 移除服务概念，函数成为一级实体，执行角色、日志、VPC 网络与公网出站直接配置在函数上；触发器与各类配置生命周期独立，通过 `FunctionName` 附着到函数（[FC 3.0 与 2.0 版本差异](https://help.aliyun.com/zh/functioncompute/feature-updates-in-function-compute-3)）。

## 核心选型

- 两套体系不可混用：FC 3.0 用 `ALIYUN::FC3::*`，函数直接作为顶层资源；旧版 FC 2.0 用 `ALIYUN::FC::*`，`ALIYUN::FC::Function` 必须从属于 `ALIYUN::FC::Service`，共享配置在服务层。按业务指定类型生成，属性与返回值不得跨体系套用；勿因本页名为 FC3 改换类型或在 FC3 模板中声明 Service。
- 随栈新建还是复用已有：新建函数声明 `ALIYUN::FC3::Function`，其他资源 `Fn::GetAtt` 取 `FunctionName`；复用已有函数不声明 Function 资源，函数名由参数 `Ref` 传入，只声明挂接的触发器或配置资源，勿虚构函数；旧版已有对象同理，由参数定位。
- 三种“并发/预留”概念不同：`ConcurrencyConfig` 预留的是账号并发额度；`ProvisionConfig` 管理常驻预留实例；函数属性 `InstanceConcurrency` 是单实例并发请求数。
- 只读取账号现状用 `DATASOURCE::*` 数据源，不创建、修改云资源，不为查询声明管理资源；`DATASOURCE::FC` 的 `Services`、`Functions`、`Aliases`、`Triggers` 查旧版服务、函数、别名、触发器列表，`CustomDomains` 查自定义域名列表；FC3 函数级对象不套用前四类。
- 资源存在性、权限、配额、网络、代码行为与部署结果属账号侧事实，需部署方核实；离线校验不能证明。

## 按要做的事选资源

### 函数与运行环境
- `ALIYUN::FC3::Function`：函数本体（代码、运行时、执行角色、日志、VPC）；代码来源 `Code` 与 `CustomContainerConfig` 二选一。见[创建与配置函数](knowledge://clouds/aliyun/products/fc3/function.md)。
- `ALIYUN::FC::Function`：旧版函数，必须从属 Service，字段不得套用 FC3 写法。见[旧版服务、函数与版本](knowledge://clouds/aliyun/products/fc3/legacy-fc.md)。
- `ALIYUN::FC::Service`：旧版函数与服务级公共配置（日志、NAS、VPC 等）的容器，仅 FC 2.0，FC3 无对应资源。见[旧版服务、函数与版本](knowledge://clouds/aliyun/products/fc3/legacy-fc.md)；删除含 VPC 的服务按交换机/安全组来源定 `DeletionForce`，见[旧版服务删除排查](knowledge://clouds/aliyun/products/fc3/legacy-fc-service-deletion.md)。
- `ALIYUN::FC::Layer` / `ALIYUN::FC3::LayerVersion`：公共依赖打包成层供函数复用；旧版层创建不需要 Service，两套字段不可混用。见[层与依赖复用](knowledge://clouds/aliyun/products/fc3/fc-layer.md)。

### 事件入口与调用行为
- `ALIYUN::FC3::Trigger`：定时、HTTP、OSS 等事件入口，按 `FunctionName` 附着，与函数生命周期独立。见[配置事件触发器](knowledge://clouds/aliyun/products/fc3/trigger.md)。
- `ALIYUN::FC::Trigger`：旧版触发器，按 `ServiceName`+`FunctionName` 定位函数；`TriggerType` 取值、角色与事件源 ARN 必填条件及 `http` 并存限制随事件源而定。见[旧版事件触发器](knowledge://clouds/aliyun/products/fc3/legacy-fc-trigger.md)。
- `ALIYUN::FC3::AsyncInvokeConfig`：异步调用行为（任务模式、事件存活时间、重试、成功/失败目标），不改动函数本体。见[异步调用配置](knowledge://clouds/aliyun/products/fc3/asyncinvokeconfig.md)。
- `ALIYUN::FC3::FunctionInvoker` / `ALIYUN::FC::FunctionInvoker`：部署期一次性主动调用，非长期事件入口；FC3 按 `FunctionName`，旧版按 `ServiceName`+`FunctionName`；入参/结果编码与异步等待见[FC3](knowledge://clouds/aliyun/products/fc3/fc3-extensions.md)与[旧版排查](knowledge://clouds/aliyun/products/fc3/legacy-fc-functioninvoker.md)。

### 并发额度与预留实例
- `ALIYUN::FC3::ConcurrencyConfig`：为函数预留账号并发额度（不是预留实例）。见[预留并发配置](knowledge://clouds/aliyun/products/fc3/concurrencyconfig.md)。
- `ALIYUN::FC3::ProvisionConfig`：预留实例与定时/指标追踪弹性策略，消除冷启动；按 `FunctionName` 定位，可选 `Qualifier` 指定别名。
- `ALIYUN::FC::ProvisionConfig`：旧版预留配置，按 `ServiceName`+`FunctionName`+`Qualifier` 三元组定位已有对象。两者见[预留实例配置](knowledge://clouds/aliyun/products/fc3/provisionconfig.md)。

### 版本发布与只读查询
- `ALIYUN::FC3::FunctionVersion`：为 FC3 函数发布版本，见[域名、版本发布与部署期调用](knowledge://clouds/aliyun/products/fc3/fc3-extensions.md)；`ALIYUN::FC::Version`：为旧版服务发布版本，见[旧版服务、函数与版本](knowledge://clouds/aliyun/products/fc3/legacy-fc.md)。
- `ALIYUN::FC::Alias`：旧版别名，为已发布服务版本提供稳定调用入口，支持灰度分流；`ServiceName` 必填且不允许更新，仅 FC 2.0，FC3 函数不套用。见[别名创建与灰度发布](knowledge://clouds/aliyun/products/fc3/legacy-fc-alias.md)。
- `DATASOURCE::FC::Aliases`：只读查询旧版服务下的别名列表；需新建或改分流时用 `ALIYUN::FC::Alias`。见[服务别名查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-aliases.md)。
- `DATASOURCE::FC::CustomDomains`：只读查询已有自定义域名列表，可选 `Prefix` 筛选；输出选择见[自定义域名列表查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-customdomains.md)。
- `DATASOURCE::FC::Functions`：只读查询旧版指定服务下已有函数列表，必填 `ServiceName`。见[函数列表查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-functions.md)。
- `DATASOURCE::FC::Services`：只读查询已有旧版服务列表，可选 `Prefix`。见[服务列表查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-services.md)。
- `DATASOURCE::FC::Triggers`：只读查询旧版指定服务与函数下已有触发器列表。定位字段、前缀与刷新策略见[触发器列表查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-triggers.md)。

### 域名与访问控制
- `ALIYUN::FC3::CustomDomain`：自定义域名（路由、证书），以自有域名对外提供服务。见[域名、版本发布与部署期调用](knowledge://clouds/aliyun/products/fc3/fc3-extensions.md)。
- `ALIYUN::FC::CustomDomain`：旧版服务下函数的自定义域名，路由按 `ServiceName`+`FunctionName` 定位；协议、证书与不可更新项见[旧版自定义域名配置排查](knowledge://clouds/aliyun/products/fc3/legacy-fc-customdomain.md)。
- `ALIYUN::FC3::VpcBinding`：为函数创建 VPC 绑定，与函数自身访问 VPC 的 `VpcConfig` 方向不同。见[域名、版本发布与部署期调用](knowledge://clouds/aliyun/products/fc3/fc3-extensions.md)。

## 关键操作判断

- 字段查证：先读本入口与专题；未覆盖或存疑查官方 ROS 类型页或按完整类型名查 API 元数据。ROS 层级、必填性与返回值以类型页为准；未展开对象查 FC API 文档，FC3 接口版本为 `2023-03-30`，两类不可替代。
- 区分错误性质：元数据 “temporarily unavailable”、域名解析失败属瞬时故障，不代表类型不存在；稍候重试一次，仍失败则如实报告并改用已核对知识。拼写、缺版本或查询参数错误先修正；必需字段无法确认时标注未确认，不猜测。
- 触发器与配置资源只声明入口或策略。完整类型清单见 [FC3 资源索引](https://help.aliyun.com/zh/ros/fc3-resources)与[资源类型索引](https://help.aliyun.com/zh/ros/developer-reference/list-of-resource-types-by-service)。
