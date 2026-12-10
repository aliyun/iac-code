# 查询复用已有地址簿

返回[云防火墙产品参考](knowledge://clouds/aliyun/products/cloudfw/cloudfw.md)。本专题整理 `DATASOURCE::CLOUDFW::AddressBook` 的只读查询决策；字段全量定义见[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudfw-addressbook)。

## 何时采用

- 地址簿已在云端存在，任务需要按 UUID 读取其地址、名称、描述、引用数或标签关系，供模板 Outputs 或下游访问控制策略复用时采用。
- 需要创建、修改或删除地址簿时不采用本数据源；对应资源类型未在离线资料中确认，先查询官方 ROS 资源目录，不臆造类型名或字段。

## 依赖与输入

- `GroupUuid` 必填，必须指向云端已有地址簿，由调用方或上游资源提供，不要臆造 UUID。常见写法是经参数传入：

```json
"GroupUuid": { "Ref": "<地址簿UUID参数名>" }
```

也可写合法 UUID 字面值，或用 `Fn::GetAtt` 取其他已声明资源的官方输出属性（这会形成对该资源的依赖）。
- 地址簿与云防火墙实例相互独立：`GroupUuid` 不是 `ALIYUN::CLOUDFW::Instance` 的输出，不需要先创建实例再查询地址簿。`GroupUuid` 与 `InstanceId` 是不同资源的不同标识，不要互相替代。

## 刷新与输出

- `RefreshOptions` 取值为 `Always` 或 `Never`，控制堆栈更新时数据源资源的刷新策略；`Never` 的摘录描述不完整，两种取值的完整语义以官方文档为准，更新敏感场景先确认。
- 已确认输出：`AddressList`、`AddressListCount`、`AutoAddTagEcs`、`Description`、`GroupName`、`GroupType`、`GroupUuid`、`ReferenceCount`、`TagRelation`、`Tags`。`AddressList`、`Tags` 等复合输出的内部结构以官方 schema 为准。

## 易错边界

- 本资源只读，不会创建地址簿；引用下游策略资源时，其类型与字段须另行核对官方 schema。
- 只能取上述官方输出属性；`InstanceId` 不在列表中，不能从地址簿数据源取实例 ID。`Ref` 与 `Fn::GetAtt` 的目标区别见主入口。

来源：[DATASOURCE::CLOUDFW::AddressBook 官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudfw-addressbook)。
