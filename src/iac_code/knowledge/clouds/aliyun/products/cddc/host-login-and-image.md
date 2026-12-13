# 配置主机登录、镜像与公网访问

本页覆盖 `ALIYUN::CDDC::MyBase` 的主机访问与初始化决策，依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cddc-mybase)。以下均为可选能力，仅在业务需要时写入。

## 登录方式取舍

三种方式按运维策略择一，不要叠加冲突配置；镜像选择（`ImageId`）本身不与凭据方式互斥，但镜像默认密码方式依赖镜像确实带默认密码：

- **设置密码**：`OsPassword`，8–30 字符，schema 标注 `CustomConstraint: ecs.password`；其余密码复杂度要求原文截断（待确认），以官方文档为准。官方允许创建后再设置密码。密码属敏感值，参数化时避免明文回显。
- **密钥对**：`KeyPairName`，使用已有 ECS 密钥对登录。
- **镜像默认密码**：`PasswordInherit` 默认 `false`；设为 `true` 时沿用镜像自带密码，官方提示此时不要再指定密码类参数（与 `OsPassword` 的完整互斥表述原文截断，待确认）。

## 镜像与初始化

- 默认镜像：使用默认镜像时**不要指定 `ImageId`**。
- 自定义镜像：`ImageId` 填自定义镜像 ID；镜像来源与登录配置需一致（如 `PasswordInherit` 依赖镜像默认密码）。
- 初始化脚本：`UserData` 原始数据最大 16KB；`UserDataInBase64` 声明数据是否已 Base64 编码，须与实际编码状态一致，否则脚本不会按预期执行。

## 公网访问

- `InternetChargeType`：公网计费方式，`AllowedValues` 为 `PayByBandwidth`（按带宽）、`PayByTraffic`（按流量）。
- `InternetMaxBandwidthOut`：最大出公网带宽（Mbit/s），官方描述取值 0–100、默认 0；schema 仅给出 `Range` Min=0，大于 0 时的附加条件原文截断（待确认），上限与附加条件以官方 schema/文档核实为准。默认 0 即不分配出公网带宽，需要公网出口时显式设置。

## 主机命名与批量后缀

- `EcsInstanceName`：实例名 2–128 字符，须以大小写字母或中文开头（完整规则原文截断，待确认）。
- `EcsHostName`：主机名，Windows 系统长度 2–15 字符，可含大小写字母等（完整字符集规则原文截断，待确认）。
- `EcsUniqueSuffix`：批量创建多实例时自动为 HostName 与 InstanceName 追加有序后缀，避免命名冲突；单实例场景无需开启。
