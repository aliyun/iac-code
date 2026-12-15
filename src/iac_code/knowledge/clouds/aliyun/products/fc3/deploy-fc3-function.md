# 部署 FC3 函数

返回入口：[函数计算 FC ROS 产品参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

何时采用：任务要求以 FC 3.0 资源族创建或更新函数时，使用 `ALIYUN::FC3::Function`（[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-function)）。函数是顶层资源，不挂在服务下；事件入口由 [ALIYUN::FC3::Trigger](knowledge://clouds/aliyun/products/fc3/attach-fc3-trigger.md) 单独声明。以下属性路径均相对资源的 `Properties`。

## 必填项与命名

- 必填：`FunctionName`、`Handler`、`Runtime`；代码包 `Code` 与容器配置 `CustomContainerConfig` 二选一。
- `FunctionName`：1~64 字符，只能含字母、数字、下划线（_）和短划线（-），不能以数字或短划线开头。
- `Runtime`：运行时标识，常见示例有 `python3.10`、`nodejs20`、`java11`、`custom`、`custom-container`；可用取值随产品演进，以官方 Schema 列表为准，不把示例当完整枚举。
- `Handler`：代码入口处理程序，格式依运行时约定（如 `<模块>.<函数>`），按任务要求取值。

## 规格

- `Cpu`：单位 vCPU，须为 0.05 的倍数，范围 0.05~16。
- `MemorySize`：单位 MB，须为 64 的倍数，范围 128 MB~32 GB。
- CPU 与 `MemorySize`（按 GB 计）比例须在 1:1 到 1:4 之间。任务指定规格时显式写入对应属性。

## 代码来源

- 代码包由 `Code.OssBucketName` 与 `Code.OssObjectName` 提供（OSS ZIP）。Bucket 必须与函数同地域，代码包由部署方预先准备且可读；模板只引用 Bucket/Object，不上传代码。
- `Code` 的子字段名固定为 `OssBucketName`、`OssObjectName`，不要套用其他资源族或 API/SDK 的参数名，也不要按字段名猜测 ROS 层级。其他代码来源方式查询官方 Schema 中 `Code` 的定义。
- 容器镜像方式用 `CustomContainerConfig`，与 `Code` 互斥。

## 执行角色（Role）

- `Role` 是执行角色的完整 ARN，函数代码借此获取临时凭证访问其他云资源。
- 使用已有角色：直接传入完整 ARN，值来自输入时用 `Ref` 引用对应参数；角色的信任策略与权限由部署方确认。
- 随栈新建角色：用 [`ALIYUN::RAM::Role`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role)，在 `AssumeRolePolicyDocument` 中信任函数计算服务，并按函数实际访问的资源授予最小权限；信任主体字符串以[官方授权文档](https://help.aliyun.com/zh/functioncompute/grant-function-compute-permissions-to-access-other-alibaba-cloud-services)为准。
- 部署身份需具备传递角色（PassRole）权限；配置 VPC 时还涉及弹性网卡（ENI）管理授权与交换机剩余可用地址，均需在目标账号核实，模板生成与离线校验不能证明这些条件成立。
- 执行角色与触发器调用角色的区别见[触发器专题](knowledge://clouds/aliyun/products/fc3/attach-fc3-trigger.md)。

## 网络与公网出站

- 函数需要访问 VPC 内资源时配置 `VpcConfig`；`VpcConfig.SecurityGroupId` 与 `VpcConfig.VSwitchIds` 必须属于 `VpcConfig.VpcId` 指定的同一 VPC。
- `VSwitchIds` 是列表，即使只用一个交换机也必须写成列表；使用哪些、几个交换机按任务要求填写，单交换机场景不构成产品全局限制。
- `InternetAccess` 是布尔值，控制函数对公网的出站；`false` 表示关闭公网出站，其余出站路径与可达性由部署方在 VPC 内规划并验证。
- 日志投递（`LogConfig`）等本页未展开的配置，先查询官方 Schema 确认字段名、类型与嵌套层级，再按启用条件填写。

最短局部片段（占位符，仅示意层级）：

```yaml
Code:
  OssBucketName: {Ref: <Bucket参数>}
  OssObjectName: {Ref: <对象键参数>}
VpcConfig:
  VpcId: {Ref: <VPC参数>}
  VSwitchIds:
    - {Ref: <交换机参数>}
  SecurityGroupId: {Ref: <安全组参数>}
```

## 可引用输出与易错边界

- `Fn::GetAtt` 可取 `FunctionName`、`FunctionId`、`ARN`（注意 `ARN` 全大写）；属性名大小写敏感，其他属性以官方 Schema 为准。
- 易错：把 FC 2.0 或其他资源族的字段层级套到 FC3；`VSwitchIds` 写成字符串、`InternetAccess` 写成字符串；OSS Bucket 与函数不同地域；交换机、安全组与 `VpcId` 归属不一致。
