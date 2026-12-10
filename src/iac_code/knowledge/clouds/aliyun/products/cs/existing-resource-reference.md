# 引用既有资源与参数选择器

返回主入口：[容器服务 Kubernetes 版（CS / ACK）](knowledge://clouds/aliyun/products/cs/cs.md)。

## 何时采用

- 复用既有 VPC、交换机、安全组、SSH 密钥对、镜像、SLS Project、集群 ID 等：声明 String 参数由调用方输入，用 `Ref` 按 ID/名称引用；不在模板中重新创建这些资源，也不硬编码 ID。无默认值要求时不设置 `Default`。
- 同栈新建的资源：下游资源用 `Ref` 或 `Fn::GetAtt` 引用其输出（如节点池、数据源取集群的 `ClusterId`）。
- 只读查询既有集群信息用数据源：见[查询既有集群的节点池](knowledge://clouds/aliyun/products/cs/nodepool-query.md)。

## 引用规则：Ref 与 Fn::GetAtt

两者合法目标不同，必须分别判断，不得合并为同一组合法目标：

- `Ref`：可引用本模板已声明的资源、已声明的参数或支持的 ROS 伪参数（如 `ALIYUN::Region`；伪参数清单以 ROS 官方文档为准）。引用参数取参数值；引用资源取其 ID 或指定返回值。
- `Fn::GetAtt`：只能获取本模板**已声明资源**的合法属性，写法为 `["资源逻辑 ID", "属性名"]`；参数与伪参数不能作为被取属性的目标。
- 最短局部片段（占位符，属性名以官方 schema 为准）：

```json
{"Ref": "<资源逻辑ID或参数名>"}
{"Fn::GetAtt": ["<集群资源逻辑ID>", "ClusterId"]}
{"Fn::GetAtt": ["<节点池资源逻辑ID>", "NodePoolId"]}
```

## 控制台参数选择器（AssociationProperty）

- `AssociationProperty` 是 `Parameters` 下对应参数定义内的参数级元数据（不是资源 `Properties`），用于控制台资源选择器，必须与参数用途一致，不得用相近名称替代。
- CS 场景引用既有资源的常用映射（常见示例，并非穷尽清单）：

| 参数用途 | AssociationProperty | 常用联动 Metadata |
| --- | --- | --- |
| 已有 VPC | `ALIYUN::ECS::VPC::VPCId` | `RegionId` |
| 已有交换机 | `ALIYUN::VPC::VSwitch::VSwitchId` | `RegionId`、`ZoneId`、`VpcId` |
| 已有 SSH 密钥对 | `ALIYUN::ECS::KeyPair::KeyPairName` | `RegionId` |
| ECS 实例规格 | `ALIYUN::ECS::Instance::InstanceType` | `RegionId`、`ZoneId`、`InstanceChargeType` |
| ECS 镜像 | `ALIYUN::ECS::Image::ImageId` | `RegionId`、`InstanceType` |
| 已有 ACK 集群 ID | `ALIYUN::CS::Cluster::ClusterId` | 联动以官方 ROS 文档为准 |

- 联动在 `AssociationPropertyMetadata` 中用 `${参数名}` 引用其他参数（如交换机参数的 `VpcId` 联动 `${<VPC参数名>}`）；`${ALIYUN::Region}` 引用栈所在地域。
- 未列出或无法确认的取值，查询 [ROS 官方文档](https://help.aliyun.com/zh/ros/developer-reference/)确认后再使用，不得臆造，也不得把某一场景的取值推广为产品全局默认。
- `String` 表示文本输入，不是资源选择器；取值被明确指定时按指定值设置，不以选择器替代。
