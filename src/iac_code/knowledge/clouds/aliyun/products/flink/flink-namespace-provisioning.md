# 在Flink实例中创建项目空间

`ALIYUN::Flink::Namespace` 用于在 `ALIYUN::Flink::Instance` 之下按业务或项目划分空间。编排前必须先确定实例来源；字段约束以[Namespace schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-namespace#concept-a20e593)为准。

## 何时采用

- 已有或同栈创建的 Flink 实例需要划分项目空间、隔离作业或配置边界时，创建 Namespace。
- 只需要调整实例规格、网络或计费时，不要用 Namespace 解决；回到[创建实时计算Flink实例](knowledge://clouds/aliyun/products/flink/flink-instance-provisioning.md)。
- 需要多个项目空间时可分别声明多个 Namespace；每个 Namespace 的 `InstanceId` 都必须指向其所属实例。

## 依赖与复用选择

- `InstanceId` 与 `Namespace` 为必填属性。`InstanceId` 必须指向所属 Flink 实例，典型顺序为先 Instance 后 Namespace。
- 同栈创建实例时，优先用 Instance 的 `InstanceId` 输出建立隐式依赖：

```json
{"InstanceId": {"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}}
```

- 复用已有实例时，`InstanceId` 可由 String 参数经 `Ref` 传入或使用显式值，无需在同栈重复声明 Instance。
- 若用 `Ref` 引用已声明的实例资源，先确认该资源类型在官方 schema 中的返回值语义；必要时可用 `DependsOn` 显式声明顺序，但它不能替代必填 `InstanceId`。
- 条件部署时，Namespace 与引用它的输出应绑定到与实例一致的创建条件，避免输出引用未创建的项目空间。

## 命名与规格

- `Namespace` 必须满足 `^[a-z][a-z0-9-]{1,60}`：以小写字母开头，后接 1–60 个小写字母、数字或连字符，总长度 2–61。该 pattern 与 Instance 的 `InstanceName` 相同，但二者是不同资源上的不同属性，不要混填。
- `ResourceSpec` 为可选 map 配置对象；官方摘要未展开子字段，需要配置规格时先查[Namespace schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-namespace#concept-a20e593)，不要凭 API/SDK 参数推断 ROS 层级。

## 输出与引用

Namespace 可用 `Fn::GetAtt` 输出 `InstanceId`、`Namespace`。下游需要项目空间名称时，可使用：

```json
{"Fn::GetAtt": ["<命名空间逻辑ID>", "Namespace"]}
```

`OrderId`、`WorkspaceId` 仅属于 Instance；对 Namespace 取这些属性不合法。

## 容易踩的坑

- 同栈创建时没有用引用建立依赖，或只写 `DependsOn` 却遗漏必填 `InstanceId`。
- 复用实例时仍同栈声明 Instance，造成重复创建或资源归属变化。
- 用实例名称、`WorkspaceId` 或 `OrderId` 代替实例 ID。
- 把 `InstanceName` 的值填进 `Namespace` 字段，或反向混用。
- 使用未经官方 schema 确认的资源 `Ref` 返回值作为实例 ID。
- 用 API/SDK 响应字段名推断 Namespace 的 ROS 输出属性。

## 官方来源

- `ALIYUN::Flink::Namespace` 资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-namespace#concept-a20e593>
- `ALIYUN::Flink::Instance` 输出与依赖来源：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-instance#concept-603a770>
- 产品指南：<https://help.aliyun.com/zh/flink/>
