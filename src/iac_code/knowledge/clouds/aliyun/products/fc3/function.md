# 创建与配置 FC3 函数

返回主参考：[函数计算 FC（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

## 何时采用

新建函数用 `ALIYUN::FC3::Function`；函数名、代码、运行时、执行角色、日志与网络都在函数级配置。复用已有函数时不声明本资源，只声明挂接资源并 `Ref` 传入函数名；需要让调用方在控制台选择已有函数名时，可在参数定义内声明 `AssociationProperty: ALIYUN::FC3::Function::FunctionName`（控制台据此查询新版函数计算的函数信息，支持 `RegionId`、`Prefix` 等元数据，见 [FC3 资源索引](https://help.aliyun.com/zh/ros/fc3-resources)）。旧版 `ALIYUN::FC::Function` 从属 Service，见[旧版服务、函数与版本](knowledge://clouds/aliyun/products/fc3/legacy-fc.md)。

## 必填项与代码来源

必填 `FunctionName`（字母、数字、下划线、短划线，不能以数字或短划线开头，长度 1~64）、`Handler`（执行入口，格式随运行时而定，如 `文件名.方法名`，须与代码包实际入口一致）、`Runtime`。官方 Schema 列出的运行时常见示例有 `nodejs20`、`python3.10`、`java11`、`custom`、`custom.debian10`、`custom-container`，支持范围随产品演进，写入前核对[类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-function)与 [CreateFunctionInput 结构](https://help.aliyun.com/zh/functioncompute/api-fc-2023-03-30-struct-createfunctioninput)，不要把示例当完整枚举。

代码形态二选一（条件必填）：ZIP 代码包配置 `Properties.Code`（Map）；容器镜像配置 `Properties.CustomContainerConfig`（Map），自定义运行时另配 `CustomRuntimeConfig`（如 `Command`、`Args`、`Port`）。`Code` 子字段均为 String：

- `Code.OssBucketName` + `Code.OssObjectName`：引用 OSS 中的代码 ZIP 包，Bucket 应与函数同地域，代码包由部署方预先上传并保证可读，模板不代传代码。
- `Code.ZipFile`：ZIP 包 Base64 编码；`Code.SourceCode`：内联源码字符串。
- `Code.Checksum`（可选）：官方描述为 CRC-64 校验值，提供后函数计算校验一致性，精确语义以官方 Schema 为准。

## 执行角色与日志

- `Role`（可选）：授权给函数计算的 RAM 角色 ARN，函数代码以此访问 OSS、表格存储等云服务（[授权说明](https://help.aliyun.com/zh/functioncompute/grant-function-compute-permissions-to-access-other-alibaba-cloud-services)）。复用已有角色直接传完整 ARN；随栈新建用 [ALIYUN::RAM::Role](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role)，信任函数计算服务（fc.aliyuncs.com）并按最小权限授权。注意 `Role` 是函数代码的运行身份，触发器 `InvocationRole` 是事件源调用函数的身份，不能互相替代。PassRole 权限、ENI 授权需在目标账号核实。
- `LogConfig`（Map，可选）：投递日志到 SLS。子字段 `Project`、`Logstore`（须预先存在或随栈创建的独立 SLS 资源）、`LogBeginRule`、`EnableInstanceMetrics`（默认 false）、`EnableRequestMetrics`（默认 true）。未配置时不要假设日志已接入 SLS。

## VPC 与公网出站

- `VpcConfig`（Map，可选）：配置后函数可访问指定 VPC 内资源，官方语法仅含 `VpcId`、`VSwitchIds`（List）、`SecurityGroupId` 三个子字段；交换机与安全组必须属于同一 VPC，按需求提供交换机列表，不要自行扩充。
- `InternetAccess`（Boolean，可选，默认 true）：公网出站开关，是 `Properties` 顶层属性，写进 `VpcConfig` 不符合官方 Schema；关闭公网出站要显式写顶层 `"InternetAccess": false`。它与 VPC 内资源访问、HTTP 触发器公网地址是不同概念；关闭公网出站且接入 VPC 后，访问公网云服务需经 VPC 内代理或私网端点，可达性由部署方验证。
- ENI 管理授权与交换机剩余可用地址需在目标账号核实。

## 规格与易混概念

仅在业务要求时写入：`Cpu`（vCPU，0.05 的倍数，0.05~16；CPU 与内存 GB 比须在 1:1~1:4）、`MemorySize`（MB，64 的倍数，128~32768）、`DiskSize`（MB，仅 512 或 10240）、`Timeout`（秒，1~86400，默认 3，超时终止执行）、`InstanceConcurrency`（单实例同时处理的请求数，与函数级预留并发 `ConcurrencyConfig` 不是同一概念，见[预留并发配置](knowledge://clouds/aliyun/products/fc3/concurrencyconfig.md)）。`EnvironmentVariables`、`Layers`、`NasConfig`、`OssMountConfig`、`TracingConfig`、`CustomDns`、`GpuConfig`、`InstanceLifecycleConfig`、`Tags` 等能力字段见官方 Schema；层引用写在 `Properties.Layers`，列表项格式以函数 Schema 为准，见[层与依赖复用](knowledge://clouds/aliyun/products/fc3/fc-layer.md)。

## 更新行为与输出

`FunctionName`、`Handler`、`Runtime`、`InternetAccess`、`Role`、`Code`、`LogConfig`、`VpcConfig` 及规格类属性允许更新；`Tags`、`DisableOndemand` 等不允许更新，其余以[官方类型页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-function)为准。`Fn::GetAtt` 可取 `FunctionId`、`FunctionName`、`ARN`；同栈挂接资源需要函数名时取 `FunctionName`，ROS 按引用解析依赖。

最短局部片段（占位符，展示代码来源与顶层 `InternetAccess` 位置）：

```json
{
  "Type": "ALIYUN::FC3::Function",
  "Properties": {
    "FunctionName": "<函数名>",
    "Runtime": "<运行时>",
    "Handler": "<执行入口>",
    "Code": {"OssBucketName": "<Bucket>", "OssObjectName": "<Object>"},
    "InternetAccess": false
  }
}
```
