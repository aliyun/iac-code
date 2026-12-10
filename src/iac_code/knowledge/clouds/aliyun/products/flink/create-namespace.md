# 在实例内创建项目空间

说明 `ALIYUN::Flink::Namespace` 的采用时机、对实例的依赖写法、命名约束与易错边界。返回[实时计算Flink版](knowledge://clouds/aliyun/products/flink/flink.md)。

## 何时采用

实例（工作空间）已存在、只缺项目空间时创建 Namespace；也可与 Instance 同栈创建，顺序为先实例后项目空间。本资源不创建实例，也不能替代 Instance。

## 依赖与输入

- `InstanceId`（必填）：指向所属 Flink 实例。同栈创建实例时写 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}`，引用同时建立隐式依赖；实例已存在时由 String 参数经 `Ref` 传入，无需在同模板再声明 Instance。需要显式顺序时可用 `DependsOn`（通用写法见[ROS 模板实践](knowledge://clouds/aliyun/products/ros/ros-template.md)）。
- `Namespace`（必填）：项目空间名称，需满足 `^[a-z][a-z0-9-]{1,60}`（小写字母开头，总长 2–61，仅小写字母、数字与连字符）。
- `ResourceSpec`（可选）：资源规格配置对象；其他部署模式的条件必选项与子字段以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-namespace#concept-a20e593)为准，不要凭 API/SDK 参数推断。

最短局部片段（占位符，非完整模板）：

```json
"<命名空间逻辑ID>": {
  "Type": "ALIYUN::Flink::Namespace",
  "Properties": {
    "InstanceId": { "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] },
    "Namespace": "<项目空间名称>"
  }
}
```

## 输出与下游引用

Namespace 的输出属性为 `InstanceId` 与 `Namespace`；`Namespace` 可供 Member 的 `Properties.Namespace` 引用（见[为项目空间添加成员](knowledge://clouds/aliyun/products/flink/add-member.md)）。

## 操作判断

- 同栈创建：先 Instance 后 Namespace，`InstanceId` 用输出属性连接，避免额外 `DependsOn`。
- 复用已有实例：只声明 Namespace，`InstanceId` 由调用方参数传入，不重建上游资源。
- 只需要项目空间或成员授权时，不为了“凑依赖”额外声明 Instance；依赖层级与资源边界分开判断。

## 易错边界

- `InstanceName` 与 `Namespace` 共用同一 `AllowedPattern`，但分属不同资源属性，不要混填。
- Member 资源上的 `Namespace` 只记录长度约束（1–60），与本资源的命名 pattern 不是同一约束，不要互相套用。
- 对未声明的 Instance 写 `Fn::GetAtt` 不合法；复用存量实例时由参数传入 `InstanceId`。
- `OrderId`、`WorkspaceId` 不是 Namespace 的输出属性。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-namespace#concept-a20e593
