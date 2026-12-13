# 按条件启用角色与资源组查询

产品入口与核心选型见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)。

## 何时采用

同一模板服务多个环境，由调用方用字符串参数选择是否创建[资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)或执行[资源组查询](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)。条件不成立的资源不会被创建或执行；适用于两类资源的任意条件组合。

## 依赖与配置判断

- 先声明 `String` 类型的环境参数（如 `Environment`），取值由调用方提供，可用 `AllowedValues` 限定取值。
- 在 `Conditions` 中为需要区分的环境值声明 `Fn::Equals` 条件：第一个操作数经 `Ref` 引用环境参数，第二个操作数为对应环境字面量；再把 `Condition` 关联到对应资源。最短常见示例：

```json
"Conditions": {
  "IsProduction": {"Fn::Equals": [{"Ref": "Environment"}, "prod"]}
}
```

- 引用条件资源属性的 Outputs 条目（`Fn::GetAtt`）必须携带与资源相同的 `Condition`。
- 通用条件语法、函数规范与 Outputs 结构见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 易错边界

- 条件不成立时资源不存在；引用其属性的输出若缺少相同条件，会因引用不存在的资源而失败，角色与数据源都要逐项核对条件一致。
- 资源与输出关联的条件名须与 `Conditions` 中的声明一致；参数 `AllowedValues` 与条件比较值保持一致，避免条件永远不成立、资源被整体跳过。
