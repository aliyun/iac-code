# FC3 函数配置与版本发布

返回[函数计算 FC / FC3 ROS 主入口](knowledge://clouds/aliyun/products/fc3/fc3.md)。本页适用于 `ALIYUN::FC3::Function` 与 `ALIYUN::FC3::FunctionVersion`；旧版服务下的函数和版本见[旧版 FC 服务与发布](knowledge://clouds/aliyun/products/fc3/fc2-service-release.md)。

## 创建函数还是复用函数

`ALIYUN::FC3::Function` 创建 FC3 函数，并承载代码、运行时、执行入口、身份、日志、网络和资源规格。`FunctionName`、`Runtime`、`Handler` 必填；`Handler` 须与代码实际入口一致，`Runtime` 的当前取值以 Schema 为准。`FunctionName` 长度 1~64，只能含字母、数字、`_`、`-`，不得以数字或 `-` 开头。可输出 `FunctionId`、`FunctionName`、`ARN`。[Function Schema 与官方示例](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-function)

只在当前栈负责函数生命周期时声明 Function。触发器、异步调用、并发或预留配置附着到已有函数时，直接传目标 `FunctionName`，不要为建立引用而重复创建函数；同栈创建时则引用 Function 的合法输出，确保先建函数再建附属配置。

## 代码、身份与网络怎样选择

- ZIP 代码使用 `Code`，自定义容器使用 `CustomContainerConfig`，两者按实际交付物选择。`Code` 可按 Schema 使用 OSS 对象、`ZipFile` 或 `SourceCode`，`Checksum` 是可选的 CRC-64 校验值。采用 OSS 来源时，Bucket 应与函数同地域，代码对象须预先上传并具备读取权限。自定义运行时的 `Command`、`Args`、`Port` 等放在 `CustomRuntimeConfig`，不要混入容器配置；具体结构以 Function Schema 为准。
- `Role` 是函数执行时访问其他云资源的身份。随栈创建 RAM Role 时，信任主体应包含 `fc.aliyuncs.com`，并按代码实际访问范围最小授权；它不是 Trigger 的 `InvocationRole`。授权判断见[函数访问其他云服务](https://help.aliyun.com/zh/functioncompute/grant-function-compute-permissions-to-access-other-alibaba-cloud-services)。
- `LogConfig` 通过 `Project`、`Logstore` 等字段接入 SLS，相关日志资源须先存在或同栈准备。`LogBeginRule`、`EnableInstanceMetrics`（默认 `false`）与 `EnableRequestMetrics`（默认 `true`）影响日志和指标采集，按观测需求设置。
- `VpcConfig` 只承载 `VpcId`、`VSwitchIds`、`SecurityGroupId`，交换机与安全组须属于所选 VPC。公网出站开关 `InternetAccess` 位于 Function 的 `Properties` 顶层，默认 `true`，不能塞进 `VpcConfig`；它不同于 VPC 内资源访问和 HTTP 触发器的公网 URL。选择 VPC 后仍需核对网络与权限路径；关闭公网出站后访问公网云服务所需的代理或私网端点、ENI 授权及交换机地址余量也不能由模板证明。

## 规格与并发不要混配

`Cpu` 以 vCPU 计，可取 0.05~16，步长 0.05；`MemorySize` 为 128 MB~32 GB且是 64 的倍数，CPU 与内存（按 GB 计）比例须为 1:1~1:4；`DiskSize` 以 MB 计，可取 512 或 10240；`Timeout` 为 1~86400 秒，默认 3。具体单位和当前边界以[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-function)为准，账号配额还需在目标账号核实。

Function 的 `InstanceConcurrency` 表示单实例同时处理的请求数；`ALIYUN::FC3::ConcurrencyConfig` 管理函数预留的账号并发额度，`ALIYUN::FC3::ProvisionConfig` 管理预留实例。三者不能相互替代，分别见[并发额度](knowledge://clouds/aliyun/products/fc3/concurrencyconfig.md)与[预留实例](knowledge://clouds/aliyun/products/fc3/provisionconfig.md)。公共依赖的复用见[层与依赖复用](knowledge://clouds/aliyun/products/fc3/fc-layer.md)。

更新函数前还要看属性能否更新：官方属性表将 `FunctionName`、`Handler`、`Runtime`、`InternetAccess`、`Role`、`Code`、`LogConfig`、`VpcConfig` 及规格类属性标为允许更新，将 `Tags`、`DisableOndemand` 等标为不可更新；其余属性以 Function Schema 为准。修改函数本体、发布 FunctionVersion 与切换旧版 Alias 是不同变更，不应合并后仍声称只改了版本指向。

## 何时发布 FunctionVersion

`ALIYUN::FC3::FunctionVersion` 为 FC3 函数发布版本，`FunctionName` 必填，`Description` 可选。目标函数须已存在或先在同栈创建，并在发布前具备预期代码与配置。官方属性表将属性标为不可更新，不要把它当作可原地改写的函数配置。

该类型不是旧版 `ALIYUN::FC::Version`，不使用 `ServiceName`，也不能直接套接 `ALIYUN::FC::Alias`。官方摘要未列 `VersionId` 输出，需要向其他资源传版本标识时先核对目标 Schema 与实际可用输出，不要编造该属性。[FunctionVersion Schema 与官方示例](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-functionversion)

函数的事件入口见[FC3 触发器](knowledge://clouds/aliyun/products/fc3/fc3-trigger.md)。模板校验只能检查结构和引用，不能证明代码包可读、权限充分、版本内容正确或运行时可用。

## 其他 FC3 生命周期资源

`ALIYUN::FC3::CustomDomain` 用于自定义域名、路由和证书，接入前提与路由核对见[自定义域名接入与路由核对](knowledge://clouds/aliyun/products/fc3/custom-domain-access.md)；`ALIYUN::FC3::FunctionInvoker` 用于部署时主动执行函数，`ALIYUN::FC3::VpcBinding` 用于 VPC 绑定。它们不是创建 Function 的默认依赖，只有需要相应能力时才选用；本页未展开的字段查 [FC3 资源索引](https://help.aliyun.com/zh/ros/fc3-resources)，不推断未核对的结构。
