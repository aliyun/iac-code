# 旧版 FC 2.0：服务、函数与版本

返回主参考：[函数计算 FC（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

## 何时采用

维护 FC 2.0 存量资源或业务明确指定旧版类型时使用 `ALIYUN::FC::*`；新建 Serverless 应用优先 FC3（见主参考核心选型）。需要为旧版函数接事件源时，见[旧版事件触发器](knowledge://clouds/aliyun/products/fc3/legacy-fc-trigger.md)；绑定自有域名时，见[旧版自定义域名配置排查](knowledge://clouds/aliyun/products/fc3/legacy-fc-customdomain.md)。旧版函数必须从属服务，服务级承载日志、NAS、VPC 等配置；两套体系属性结构不可混用，按指定类型生成，不要擅自改名或换类型。

## ALIYUN::FC::Service（服务）

服务是旧版函数与服务级公共配置的容器，也是旧版运维管理的基本单位：一个服务可表示一个应用，同一应用的不同函数放在同一服务下，共享服务级资源（日志库、服务角色等）；服务之间不共享任何资源、没有任何依赖。按应用与共享配置的边界划分服务，跨服务不能引用彼此的服务级配置（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-service#concept-186414)）。必填 `ServiceName`（String，长度 1~128 个字符，以英文字母或下划线开头，可含字母、数字、下划线和短划线；不允许更新）。常用可选输入（仅在业务要求时写入，均位于 `Properties` 顶层）：

- `Description`；`InternetAccess`（Boolean，true 开启公网访问）；`Role`（授予函数计算所需权限的 RAM 角色 ARN，官方列出的使用场景包括把函数日志投递到用户日志库、为函数执行中访问其他云资源生成 Token；配置 `VpcConfig` 时的 ENI 授权建议见[旧版服务删除与 ENI 清理排查](knowledge://clouds/aliyun/products/fc3/legacy-fc-service-deletion.md)）。
- `LogConfig`、`NasConfig`、`VpcConfig`、`OssMountConfig`、`TracingConfig`（均为 Map，分别是日志投递、NAS 挂载、VPC 网络（在指定 VPC 内创建 ENI）、OSS 挂载与链路追踪）；除 `VpcConfig` 外的子字段未在本页展开，需要时查官方类型页，不得凭 FC API/SDK 参数名推断层级。更新资源栈时若要移除 `VpcConfig` 或 `NasConfig`，官方类型页对这两项分别规定了专门的取值，按类型页对应属性说明填写，不要自行推断清空写法。
- `VpcConfig` 仅在业务要求服务访问 VPC 时写入；一经指定，`VpcId`（String）、`VSwitchIds`（List，交换机 ID 列表）、`SecurityGroupId`（String）三项子字段必填，`ZoneId`（String）可选，均位于 `VpcConfig` 内而非服务顶层（[VpcConfig 属性](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-service)）。交换机/安全组复用已有资源时由参数传入，同栈创建时引用同栈网络资源输出；其来源同时决定删除时 `DeletionForce` 的取值。
- `DeletionForce`（Boolean，默认 false，允许更新）：仅在指定 `VpcConfig` 时生效，决定删除服务是否等待函数计算清理 ENI；取值按交换机/安全组是参数传入的既有资源还是同栈创建区分，取值判断、一小时静默窗口、角色权限建议与删除失败排查见[旧版服务删除与 ENI 清理排查](knowledge://clouds/aliyun/products/fc3/legacy-fc-service-deletion.md)。
- `Tags`（List，最多 20 项，每项 `Key` 必填、`Value` 可选）；`VpcBindings`（List，最多 20 项）：限定函数仅能通过指定 VPC 调用，默认未绑定时可通过公网与内网端点调用。

`Fn::GetAtt` 返回值完整列表：`InternetAccess`、`LogProject`、`Logstore`、`Role`、`ServiceId`、`ServiceName`、`Tags`、`VpcId`。这些是 Service 管理资源的输入/输出，不是数据源或 FC3 资源的字段。只复用、不改动已有服务时，用 `DATASOURCE::FC::Services` 只读查询服务列表即可，见[服务列表查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-services.md)，不要为查询声明 Service 管理资源。

输入与输出不要混用：`ServiceName` 是唯一必填输入，由外部传入时用无默认值的 `String` 参数 `Ref` 绑定。参数定义只写 `Type` 与业务明确要求的约束或元数据（如指定的 `AllowedValues`、Json 参数的 `NoEcho`）；`Description`、`Label` 等未要求的字段一律不加，即使看似无害，也不得以“校验通常容忍多余字段”为由放宽字段范围。不要误用其他资源或数据源的参数。VPC 访问由输入 `VpcConfig` 配置；`VpcId` 是 `Fn::GetAtt` 返回的 VPC ID，不是输入属性，不写进 `Properties`，也不要用参数回显替代该返回值。返回属性可直接 `Fn::GetAtt` 引用，不要为了引用 `VpcId` 而补配业务未要求的 `VpcConfig` 等可选输入；可选输入仅在业务明确要求时写入，返回值实际内容属账号侧事实。

## ALIYUN::FC::Function（旧版函数）

旧版函数必须从属于 `ALIYUN::FC::Service`，通过 `ServiceName` 定位所属服务；这是与 FC3 函数（顶层一级实体）的关键差异，不要套用 `ALIYUN::FC3::Function` 的属性写法。必填四项（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-function)）：

- `ServiceName`（String，1~128）：所属服务，同栈新建用 `Fn::GetAtt` 取 Service 的 `ServiceName`，复用已有服务用参数 `Ref`。
- `FunctionName`（String，1~128）：以字母或下划线开头，可含字母、下划线、数字、短划线。
- `Runtime`：官方页常见示例有 `nodejs6`、`nodejs8`、`nodejs10`、`nodejs12`、`python3`、`java8`、`custom`、`custom-container`，取值随产品演进，写入前核对官方类型页，不要把示例当完整枚举。
- `Handler`：函数执行入口（如 `index.handler`），格式与语言相关，须与代码包实际入口一致。

与 FC3 的关键差异及条件字段：`Timeout` 取值 1~600 秒、默认 3（FC3 为 1~86400）；`InitializationTimeout` 1~300 秒、默认 3，配合可选 `Initializer` 初始化入口；`CAPort`（自定义 HTTP Server 监听端口，默认 9000）在 `Runtime` 为 custom/custom-container 时生效；`CustomContainerConfig` 在 `Runtime` 为 custom-container 时生效。`Code`（Map，代码 ZIP 包）、`MemorySize`、`EnvironmentVariables`、`InstanceConcurrency`（1~100）等可选，仅在业务要求时写入。

更新行为：`ServiceName`、`FunctionName` 不允许更新；`Handler`、`Runtime`、`Code`、`Timeout` 等允许更新。`Fn::GetAtt`：`FunctionId`、`ServiceName`、`ARN`、`FunctionName`、`ServiceId`。

## ALIYUN::FC::Version（服务版本发布）

为 `ServiceName` 指定的旧版服务发布版本，供后续按版本引用（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-version#concept-2454758)）。必填 `ServiceName`（String，长度 1~128）；`Description` 可选，官方摘要未列约束，仅在业务要求时写入。服务须已存在（参数传入并 `Ref`）或同栈新建（对已声明 Service 资源 `Fn::GetAtt` 取 `ServiceName`）。

`Fn::GetAtt` 返回值完整列表：`ServiceName`、`VersionId`。`VersionId` 是发布出的版本标识；只需要传入的服务名本身时也可 `Ref` 入参。与 FC3 函数级版本类型 `ALIYUN::FC3::FunctionVersion`（见[域名、版本发布与部署期调用](knowledge://clouds/aliyun/products/fc3/fc3-extensions.md)）是服务级与函数级两套类型，字段不可混用、不要互相替代。服务是否存在、版本能否发布成功属账号侧事实，离线校验不能证明。需要为该版本提供稳定调用入口或按权重灰度分流时，用 `ALIYUN::FC::Alias` 创建别名，见[别名创建与灰度发布](knowledge://clouds/aliyun/products/fc3/legacy-fc-alias.md)。
