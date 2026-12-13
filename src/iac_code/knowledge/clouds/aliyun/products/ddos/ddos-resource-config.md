# 配置端口转发规则与防护策略

返回产品入口：[DDoS 防护](knowledge://clouds/aliyun/products/ddos/ddos.md)。本页收纳 `ALIYUN::DDoSPro::Port` 与 `ALIYUN::DDoS::Policy` 的取值细节、传参与组合写法及未核实事项；选型结论与资源依赖见产品入口，迁移既有规则与替换语义见[迁移高防端口转发规则与保护既有资源](knowledge://clouds/aliyun/products/ddos/port-migration.md)。

## Policy 取值细节

依据 [ALIYUN::DDoS::Policy 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddos-policy)，以下仅覆盖已核实字段，表外属性使用前查官方 schema。

- `ActionType`（string，可选）：操作类型，仅场景要求对应操作时填写。`AllowedValues` 为整数枚举 `[10, 11, 12, 13, 20, 21, 22, 23, 30, 31, 32, 34, 40, 41, 42, 50, 51, 52, 60, 61, 62, 63]`；已核实语义仅 `10` 修改策略名称、`11` 修改白名单及白名单超时，其余取值说明在已核实摘录中被截断。声明类型为 string 而枚举为整数，按字符串还是数值写入必须在填写前按官方 schema 确认，不得发明枚举外取值。
- `Content`（map，可选）：策略配置内容，是配置对象而非列表，不要与列表字段混淆；内部键结构未核实，使用前必须查官方 schema，不得臆造子字段名或层级。
- `Type` 的 `AllowedValues` 字面量为 `["default", "l3", "l4"]`；`l4` 的完整描述以官方文档/schema 为准。
- `PolicyId` 常用于栈输出标识策略；`Ref` 对各资源的具体返回值语义未在已核实摘录中覆盖，需要时查官方资源定义。

## Port 传参与组合

- `RealServers` 是列表属性，经参数传入时常用 `Type: Json` 的参数承载并经 `Ref` 引用；不要把源站 IP 数组写成逗号分隔字符串。
- 敏感值（如源站地址列表）以参数传入；是否设置 `NoEcho: true` 以用户明确要求为准，不作为全局默认。
- Port 与 Policy 是场景级组合，确有创建顺序要求时用 `DependsOn` 显式声明。最短局部片段（占位符名称按用户指定替换，不是完整模板）：

```json
"PortRule": {
  "Type": "ALIYUN::DDoSPro::Port",
  "Properties": {
    "FrontendProtocol": "tcp",
    "InstanceId": { "Ref": "InstanceIdParam" },
    "RealServers": { "Ref": "RealServersParam" }
  }
},
"PolicyRule": {
  "Type": "ALIYUN::DDoS::Policy",
  "DependsOn": "PortRule",
  "Properties": {
    "PolicyName": { "Ref": "PolicyNameParam" },
    "Type": "default"
  }
}
```

- 输出引用已核实属性：Port 用 `{"Fn::GetAtt": ["PortRule", "FrontendPort"]}`，Policy 用 `{"Fn::GetAtt": ["PolicyRule", "PolicyId"]}` 等；可选属性（`FrontendPort`/`BackendPort`、黑白名单、`Content`）仅在用户要求或满足启用条件时写入，不主动补齐可选默认值。

## 多环境条件创建写法

- 用户要求参数全部由调用方提供时，不为参数设置 `Default`；ROS 参数 schema 没有 `Required` 字段，参数的「必填」语义通过不设置 `Default` 表达，不得添加 `Required: true` 等 schema 外字段。参数字段细节见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 条件在 `Conditions` 中定义，常用 `Fn::Equals`（第一个操作数 `Ref` 环境参数，第二个操作数为对应环境值），最短局部片段：

```json
"UseProd": { "Fn::Equals": [ { "Ref": "Env" }, "prod" ] }
```

- `Condition` 挂载位置：资源定义内与 `Type`/`Properties` 同层，输出定义内与 `Value` 同层，不得写入 `Properties` 内部；条件名必须已在 `Conditions` 中定义。输出引用条件创建的资源时，为该输出附加相同条件，避免资源未创建时输出取值失败。

## 未核实事项

使用前查 ROS `GetResourceType` 元数据或官方资源文档（[Port](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddospro-port)、[Policy](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddos-policy)），仍无法确认时如实说明，不得编造取值：

- `Content` 内部键结构；`ActionType` 完整枚举语义与取值写法；`Type` 取值 `l4` 的完整描述；
- Port 除 `FrontendPort` 外的输出属性；`Ref` 对各资源的具体返回值语义；
- 高防实例的资源类型及其属性（已核实摘录未包含，实例 ID 由参数传入或引用已声明资源）；
- `ALIYUN::DDoSPro::Port` 是否支持资源导入及其标识符属性（见[迁移专题](knowledge://clouds/aliyun/products/ddos/port-migration.md)）。
