# 配置 SelectDB 访问与连接

本专题适用于 `ALIYUN::SELECTDB::DBInstance` 创建时的初始访问配置，以及创建后的连接信息引用。完整约束和属性更新支持以 [ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)及当前 `GetResourceType` 为准。产品入口与选型见[云数据库 SelectDB 版](knowledge://clouds/aliyun/products/selectdb/selectdb.md)。

## 初始账号与密码

`AccountPassword` 是可选的实例登录密码属性；资源定义说明当前账号名只能为 `admin`，不要在模板中虚构其他管理员账号名。密码须满足官方 `AllowedPattern`：

```text
^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[!@#$%^&*()_+-=]).{8,32}$
```

即长度为 8–32 位，同时包含小写字母、大写字母、数字和指定特殊字符。真实密码不要在知识库、模板示例或日志中留档；通过参数传入时按 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)使用 `NoEcho`，避免明文硬编码。

## IP 白名单与连接地址

`SecurityIPList` 是可选的默认 IP 白名单，列表项为 string，整个列表长度为 1–1000。仅加入业务实际需要的访问来源，并随网络方案一起复核；长度约束不是每个字符串的长度，也不代表列入白名单后即可绕过其他网络或权限检查。未要求配置白名单时，不主动填入宽泛来源。

`ConnectionString` 是创建资源时的可选输入属性，不是 `Fn::GetAtt` 输出。已有实例的白名单变更或运行时访问故障，应结合[阿里云产品指南](https://help.aliyun.com/zh/selectdb/)排查，而不是仅检查 ROS 语法。

## 创建结果与引用

需要获取创建结果时，使用已声明实例的逻辑 ID 读取已核实输出：

- `DBInstanceId`：实例 ID，局部表达式为 `{"Fn::GetAtt": ["<实例逻辑ID>", "DBInstanceId"]}`。
- `VpcConnectionString`：VPC 连接地址，局部表达式为 `{"Fn::GetAtt": ["<实例逻辑ID>", "VpcConnectionString"]}`。

`Fn::GetAtt` 的第一个元素必须是 `Resources` 中已声明的资源逻辑 ID（以调用方明确指定的为准，不一定等于类型短名，判定见[规划并创建 SelectDB 实例](knowledge://clouds/aliyun/products/selectdb/create-instance.md)），不能填参数名；第二个元素必须是该资源支持的输出属性。不要把可选输入 `ConnectionString` 与输出 `VpcConnectionString` 混用。现有资料未给出对该资源直接 `Ref` 的返回值；需要实例 ID 时使用上述输出属性，不要假设 `Ref` 与其等价。

## 变更与排查边界

创建时支持密码、白名单或连接属性，不等于这些属性都支持通过 ROS 原地更新。修改既有实例前，先核对目标属性的更新支持和对应产品操作文档。

连接失败时分别确认实例状态、访问来源、白名单及网络路径；获得 `VpcConnectionString` 不等于连接已经验证成功。本地模板检查也不能证明白名单已生效、网络可达或实例运行正常。
