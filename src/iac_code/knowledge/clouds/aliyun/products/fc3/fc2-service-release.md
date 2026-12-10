# 旧版 FC 服务、函数与版本发布

返回[函数计算 FC / FC3 ROS 主入口](knowledge://clouds/aliyun/products/fc3/fc3.md)。本页适用于明确使用 `ALIYUN::FC::*` 的旧版资源体系；FC3 没有 Service 层级，不得把本页类型或属性套到 `ALIYUN::FC3::*`。

## 服务与函数：先确定谁已存在

`ALIYUN::FC::Service` 是旧版函数的服务边界；`ALIYUN::FC::Function` 必须从属于服务，同一服务下函数共享授权、日志等服务配置。函数必填 `ServiceName`、`FunctionName`、`Runtime`、`Handler`，可输出 `FunctionId`、`FunctionName`、`ServiceName`、`ServiceId`、`ARN`。复用已有服务和函数时传入名称即可，不为发布或查询重复声明管理资源；同栈新建时用相应资源的合法输出建立依赖。[Function Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-function)

Service 的 `ServiceName` 为 String、必填、长度 1~128。会影响设计或拆除顺序的可选配置包括：

- `Role` 授予函数计算访问用户云资源的权限；`LogConfig`、`NasConfig`、`OssMountConfig`、`VpcConfig`、`TracingConfig` 分别配置日志、NAS、OSS、VPC 与链路追踪，嵌套字段以 Service Schema 为准。
- `InternetAccess` 控制公网访问；`VpcBindings` 限制仅从指定 VPC 调用，最多 20 项；未绑定时可使用公网与内网端点。
- `DeletionForce` 默认 `false`，仅在配置 `VpcConfig` 时有意义；为 `true` 时删除服务不等待网络接口清理。`Tags` 最多 20 项，每项含 `Key` 与 `Value`，其中 `Key` 必填。
- `Fn::GetAtt` 可输出 `InternetAccess`、`LogProject`、`Logstore`、`Role`、`ServiceId`、`ServiceName`、`Tags`、`VpcId`。这些不是别名数据源的输出。

来源：[Service Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-service#concept-186414)。

## 先发布版本，再让别名指向它

`ALIYUN::FC::Version` 为指定旧版服务发布版本，`ServiceName` 必填、长度 1~128，`Description` 可选；服务及其目标函数须已存在或先在同栈创建。`Fn::GetAtt` 可读取 `ServiceName`、`VersionId`，其中 `VersionId` 供后续别名或调用方按版本引用。版本能否发布及是否包含预期函数状态须在目标账号核实。[Version Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-version#concept-2454758)

`ALIYUN::FC3::FunctionVersion` 则是 FC3 的函数版本资源，以 `FunctionName` 定位函数；不要用 `ALIYUN::FC::Version` 的 `ServiceName` 或旧版 `ALIYUN::FC::Alias` 替代 FC3 对应能力。[FC3 函数与版本](knowledge://clouds/aliyun/products/fc3/fc3-function.md)

需要让已有别名指向新已发布版本时，先完成版本发布，再按[别名最小切换](knowledge://clouds/aliyun/products/fc3/alias-version-rollout.md)单独变更；不要在同次变更中修改函数或触发器后仍声称只切换了别名。
