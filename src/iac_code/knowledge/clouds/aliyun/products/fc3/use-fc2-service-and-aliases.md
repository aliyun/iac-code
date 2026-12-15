# 使用 FC 2.0 服务与查询别名

返回入口：[函数计算 FC ROS 产品参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

何时采用：任务指定 FC 2.0 资源族（`ALIYUN::FC::*`、`DATASOURCE::FC::*`），或目标资源按“服务—函数”组织时。本族与 FC 3.0 的 Schema 不同，属性不可跨族混用，也不得凭 FC3 或 API/SDK 参数互推本族字段；FC3 资源见[部署 FC3 函数](knowledge://clouds/aliyun/products/fc3/deploy-fc3-function.md)与[触发器专题](knowledge://clouds/aliyun/products/fc3/attach-fc3-trigger.md)。

## 层级与共享配置

函数必须从属于服务，一个服务下的所有函数共享该服务的授权、日志设置等属性（[ALIYUN::FC::Function 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-function)）。因此授权（`Role`）、日志（`LogConfig`）、网络（`VpcConfig`）等配置写在服务级，不写在函数上；照搬 FC3 把这些写在函数上会放错层级。

## 创建服务：ALIYUN::FC::Service

[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-service#concept-186414)。

- `ServiceName` 必填字符串，长度 1~128，是服务标识；函数与别名数据源都靠它关联服务。
- 服务级共享配置（均可选，启用条件与完整定义以官方 Schema 为准）：`Role`（授权函数计算访问用户云资源，如推送日志到用户日志库）、`LogConfig`（函数执行日志投递到指定日志库）、`NasConfig`（挂载 NAS）、`OssMountConfig`（OSS 挂载）、`VpcConfig`（在指定 VPC 内配置 ENI）、`InternetAccess`（布尔，`true` 开启公网访问）、`TracingConfig`（链路追踪）。
- `Tags`：创建时最多 20 个，每项含 `Key`、`Value`；`Key` 的完整约束以官方 Schema 为准。
- `VpcBindings`：限定函数只能由指定 VPC 调用，列表上限 20；默认（未限制时）可通过公网与内网 Endpoint 调用函数，完整规则以官方 Schema 为准。
- `DeletionForce`：布尔，默认 `false`；仅在配置了 `VpcConfig` 时有意义，置 `true` 表示删除服务时不等待网络接口（ENI）清理完成即强制删除。是否强删按任务对清理时序的要求显式选择。
- `Fn::GetAtt` 可取 `ServiceId`、`ServiceName`、`Role`、`LogProject`、`Logstore`、`InternetAccess`、`VpcId`、`Tags`；需要服务接入的 VPC ID 时取服务资源的 `VpcId` 属性。属性名大小写敏感，其余字段与完整约束以官方 Schema 为准。

## 在服务下创建函数：ALIYUN::FC::Function

[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-function)。

- 必填：`ServiceName`、`FunctionName`、`Handler`、`Runtime`。`ServiceName` 建立对服务的从属关系：复用已有服务时由参数传入并用 `Ref` 引用，同栈新建服务时用 `Fn::GetAtt` 取服务资源的 `ServiceName`，不要硬编码服务名。服务不存在时函数无法创建，复用场景由部署方确认服务已存在。
- `ServiceName` 与 `FunctionName` 均不允许更新，命名要在创建前定好。`ServiceName` 长度 1~128；`FunctionName` 长度 1~128，以英文字母或下划线开头，可含字母、下划线、数字和短划线。
- `Handler` 格式与语言相关（如 Python 的 `index.handler` 对应 `index.py` 中的 `handler` 入口）；`Runtime` 常见取值如 `python3`、`nodejs12`、`java8`、`custom`、`custom-container`，完整支持列表以官方 Schema 为准，不据此当作校验白名单。
- 条件配置：`Runtime` 为 `custom-container` 时用 `CustomContainerConfig` 配置自定义容器镜像；`CAPort`（自定义 HTTP Server 监听端口，默认 9000）仅在 `Runtime` 为 `custom` 或 `custom-container` 时生效。
- `Code` 支持 `OssBucketName`+`OssObjectName`（OSS ZIP 包）、`ZipFile`（ZIP 包 Base64 编码）、`SourceCode`（源码字符串，最长 4096 字符，支持 Node.js、PHP、Python，ROS 会写入名为 index 的 UTF-8 文件）；同时指定时优先级由高到低为 `ZipFile`、`SourceCode`、OSS Bucket/Object。OSS 代码包由部署方预先准备且可读。
- 常用规格约束：`Timeout` 1~600 秒（默认 3）；`InstanceConcurrency` 1~100；`MemorySize` 单位 MB，取值与实例类型（`InstanceType`，默认 `e1`）相关，官方定义列出的取值如 128、256、512、1024、1536、2048、2560、3072 MB，完整约束以官方 Schema 的 `MemorySize` 与实例类型文档为准。
- `Fn::GetAtt` 可取 `FunctionId`、`FunctionName`、`ARN`、`ServiceName`、`ServiceId`。

服务依赖的最短局部片段（占位符，仅示意引用层级）：

```json
"ServiceName": { "Fn::GetAtt": ["<服务逻辑ID>", "ServiceName"] }
```

## 查询既有服务的别名：DATASOURCE::FC::Aliases

[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-aliases#concept-2c05bf4)。

- 只读数据源，查询指定服务的别名列表，不创建或修改资源；目标服务须在部署时已存在。
- `ServiceName` 必填：查询既有服务时由参数 `Ref` 传入；查询同栈新建服务时引用 `ALIYUN::FC::Service` 的 `ServiceName` 输出。
- `Prefix` 可选，只返回以该前缀开头的别名名称（如 `Prefix` 为 `a` 时只返回以 `a` 开头的名称，此为常见示例而非取值限制）。
- `RefreshOptions` 可选，栈更新时数据源的刷新策略，AllowedValues 为 `Always`、`Never`；各取值语义与默认值以官方 Schema 为准。
- `Fn::GetAtt` 可取 `AliasNames`（别名名称列表）、`Aliases`（别名详情列表，元素含 `AliasName`、`Description`、`VersionId`、`AdditionalVersionWeight` 等）；`AdditionalVersionWeight` 是别名指向的灰度版本及权重，由版本号和对应权重组成，灰度版本只在调用函数时生效。
- 查询结果依赖目标账号中该服务的真实别名；离线校验只能确认引用合法，不能证明别名存在或数量。查询结果为空不代表查询写法错误，先核对服务名与前缀。按环境取舍查询时，数据源与其输出可用同一 ROS 条件控制是否生效，条件写法以 ROS 官方文档为准。

## 复用还是随栈创建 / 易错边界

- 只需读取既有服务的别名 → 只声明 `DATASOURCE::FC::Aliases`，不为此创建服务；要创建或修改别名需查 FC 2.0 对应资源定义，本页未覆盖。
- 新建环境 → `ALIYUN::FC::Service` 与 `ALIYUN::FC::Function` 同栈创建，函数的 `ServiceName` 引用服务输出；授权、日志等写在服务级。
- 别名属于 FC 2.0 服务层概念；FC3 函数的版本/别名引用方式不同（如 Trigger 的 `Qualifier`），不要跨族套用。
- 服务删除涉及 ENI 清理（见 `DeletionForce`），栈删除只影响栈内资源，已有服务不受影响。
- 资料摘录中描述被截断的属性（如 `Role`、`TracingConfig`、`VpcBindings` 的完整语义）以官方 Schema 为准，不据摘录推断完整约束或枚举；本页未覆盖的字段查询对应官方 Schema 后再写入模板。
