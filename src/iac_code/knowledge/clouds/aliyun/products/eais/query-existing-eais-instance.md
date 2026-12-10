# 复用与查询已有 EAIS 实例（DATASOURCE::EAIS::Instance）

返回[EAIS 产品入口](knowledge://clouds/aliyun/products/eais/eais.md)。

## 何时采用

实例已在堆栈外存在、模板只需读取其属性（如 `ZoneId`）供输出或其他资源使用时，声明本数据源；同栈新建实例后需要集中读取属性时也可用。数据源只读，声明它不会创建或修改任何资源。

## 依赖什么

- `InstanceId`（String，必填）：两种合法来源——查询堆栈外已有实例时，由已声明 String 参数经 `Ref` 提供；查询同栈新建实例时，用 `Fn::GetAtt` 引用 `ALIYUN::EAIS::Instance` 的 `InstanceId` 输出，该引用同时表达资源间依赖（创建见[创建 EAIS 实例](knowledge://clouds/aliyun/products/eais/create-eais-instance.md)）。若改用 `Ref` 引用实例资源，先核实该资源类型 `Ref` 的返回值语义再决定写法。
- `RefreshOptions`（String，可选）：堆栈更新时数据源的刷新策略，Schema `AllowedValues` 仅 `Always`、`Never`；`Never` 表示堆栈更新时不刷新，完整语义以官方文档为准。默认值未核实，需要时查官方资源定义；仅在需要控制刷新行为时写入。

## 查询结果怎么用

输出属性列表与 `ALIYUN::EAIS::Instance` 一致（见[创建 EAIS 实例](knowledge://clouds/aliyun/products/eais/create-eais-instance.md)「输出」），经 `Fn::GetAtt` 获取，目标必须是已声明的数据源资源；已核实列表不含 `Status`。

## 按环境条件查询（操作决策）

需要按环境开关控制是否查询与是否返回输出时：

- 在 Conditions 中用 `Fn::Equals` 声明条件：第一操作数为环境参数的 `Ref`，第二操作数为对应环境字面量。这是已核实的比较写法；其他操作数形式未核实，需要时查 ROS 官方函数文档（通用条件部署见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)）。
- 数据源资源与引用它的输出挂同一 `Condition`；条件为假时资源不创建、输出不返回，避免输出引用未创建的资源。
- Conditions 中允许存在未被任何资源或输出引用的条件；需要按环境粒度逐项声明时，逐个候选值声明对应条件即可。
- 条件控制不改变必填要求：条件为真时 `InstanceId` 仍须齐全且取值合法。

最短局部片段（尖括号为占位符，非完整模板，名称与取值以用户指定为准）：

```json
{
  "Conditions": {
    "<条件名>": { "Fn::Equals": [ { "Ref": "<环境参数名>" }, "<环境值>" ] }
  },
  "Resources": {
    "<查询逻辑ID>": {
      "Type": "DATASOURCE::EAIS::Instance",
      "Condition": "<条件名>",
      "Properties": { "InstanceId": { "Ref": "<实例ID参数名>" } }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": { "Fn::GetAtt": ["<查询逻辑ID>", "ZoneId"] }
    }
  }
}
```

## 易错边界

- 数据源不是创建资源；`InstanceId` 缺失即不合法。
- `ZoneId` 是输出属性而非输入属性，不要写入 Properties。

来源：[DATASOURCE::EAIS::Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eais-instance)。
