# 配置 SelectDB 访问与连接

本专题适用于 `ALIYUN::SELECTDB::DBInstance` 创建时的初始访问配置和创建后的连接信息引用。完整约束与更新支持见 [ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)；产品入口与症状分诊见[云数据库 SelectDB 版](knowledge://clouds/aliyun/products/selectdb/selectdb.md)。

## 初始账号与密码

`AccountPassword` 是可选实例登录密码属性；资源定义说明当前账号名只能为 `admin`。当前资源 schema 的 `AllowedPattern` 为：

```text
^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[!@#$%^&*()_+-=]).{8,32}$
```

该表达式要求长度 8–32 位并同时包含小写字母、大写字母、数字和指定特殊字符；资源定义页中文描述写“至少三种”，不要在两者之间自行发明第三套规则，模板校验以当前 schema 为准，实际报错以官方定义和返回信息为准。真实密码不要留档；通过参数传入时按 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)使用 `NoEcho`。

## IP 白名单与连接地址

`SecurityIPList` 是可选默认 IP 白名单，列表项为 string，整体长度 1–1000；该长度不是单个字符串长度，也不代表可绕过其他网络或权限检查。仅加入实际访问来源，未要求时不填宽泛来源。

`ConnectionString` 是创建资源时的可选输入属性。既有实例的白名单变更或运行时访问故障，结合[阿里云产品指南](https://help.aliyun.com/zh/selectdb/)排查，而不是仅检查 ROS 语法。

## 创建结果与引用

读取已核实输出时，使用已声明实例的逻辑 ID：

- `DBInstanceId`：实例 ID，局部表达式为 `{"Fn::GetAtt": ["<实例逻辑ID>", "DBInstanceId"]}`。
- `VpcConnectionString`：VPC 连接地址，局部表达式为 `{"Fn::GetAtt": ["<实例逻辑ID>", "VpcConnectionString"]}`。

`Fn::GetAtt` 的第二个元素必须是该资源支持的输出属性，不要把可选输入 `ConnectionString` 与输出 `VpcConnectionString` 混用；第一个元素与参数、属性引用共用同一逻辑 ID，绑定规则见[规划并创建 SelectDB 实例](knowledge://clouds/aliyun/products/selectdb/create-instance.md)。现有资料未给出对该资源直接 `Ref` 的返回值；需要实例 ID 时使用 `DBInstanceId`，不要假设 `Ref` 与其等价。

## 输入、输出与查询边界

创建资源输出属性与只读查询接口返回字段分别核对；不能把 `Fn::GetAtt` 属性当作查询字段，也不能把查询字段填入 `Fn::GetAtt`。创建时支持密码、白名单或连接属性，不等于这些属性都支持通过 ROS 原地更新；官方资源定义中 `AccountPassword`、`SecurityIPList`、`ConnectionString` 等已展示属性的允许更新列均为否，核对步骤、产品侧途径与更换实例迁移决策见[迁移 SelectDB 实例配置并保护既有实例](knowledge://clouds/aliyun/products/selectdb/migrate-configuration.md)。连接失败与本地校验边界见[SelectDB 实例常见故障与配置排查](knowledge://clouds/aliyun/products/selectdb/troubleshooting.md)。
