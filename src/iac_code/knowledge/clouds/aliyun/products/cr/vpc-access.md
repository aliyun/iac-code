# ACR 企业版 VPC 内网访问与解析

## 何时采用
- 需要让指定 VPC 内客户端通过内网访问 ACR 企业实例的镜像仓库或 Chart 模块时，使用 `ALIYUN::CR::InstanceVpcEndpointLinkedVpc` 将实例绑定到已有 VPC 与该 VPC 内的交换机。
- 该资源只建立“实例模块 ↔ VPC”的访问绑定，不创建 VPC、交换机或 ACR 实例；复用已有网络时只声明绑定资源。
- 绑定不改变仓库可见性与 RAM 授权：私有仓库不会因绑定 VPC 自动公开，公开仓库的访问控制也不由绑定决定。

## 字段与依赖
- `Properties.InstanceId`：必填，企业实例 ID；随栈新建实例用 `Fn::GetAtt` 读取 `InstanceId`，已有实例用 `Ref` 引用参数。
- `Properties.VpcId`：必填，已有 VPC ID，须与企业实例同地域。
- `Properties.VswitchId`：必填，属于上述 VPC 的交换机 ID。属性名精确拼写为 `VswitchId`，其中 `switch` 的 `s` 为小写。
- `Properties.ModuleName`：可选，指定要访问的模块；常见示例为 `Registry`、`Chart`，完整取值以 [ALIYUN::CR::InstanceVpcEndpointLinkedVpc](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-instancevpcendpointlinkedvpc) 为准。
- `Properties.EnableCreateDNSRecordInPvzt`：可选布尔，控制是否自动创建 PrivateZone 解析记录。明确要求自动解析时设为 `true`；已自管解析并明确要求关闭时设为 `false`。
- 可返回 `VpcId`、`InstanceId` 与 `VswitchId`，供输出或下游引用。

## 易错边界
- VPC 与交换机必须满足同地域和从属关系；跨地域或交换机不属于目标 VPC 时，绑定不能达到预期内网访问效果。
- 官方 DNS 属性是 `EnableCreateDNSRecordInPvzt`（对应 PrivateZone）；不要使用 `EnableCreateDNSRecordInACR` 等近似拼写。
- 绑定只解决网络可达性，不授予 RAM 权限，也不改变仓库 `RepoType` 可见性。
- 网络与解析的实际运行状态由部署方核验。
