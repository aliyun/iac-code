# ROS 资源栈事件通知

CreateStack 创建资源栈、CreateChangeSet 创建变更集时可以在请求中传 `NotificationURLs` 设置回调地址。Python SDK 对应 `notification_urls`。

直接调用 UpdateStack 更新或 DeleteStack 删除资源栈都不接受 `NotificationURLs` 入参。已配置通知的栈仍可能因这些操作产生通知。

操作已有栈前，用 GetStack 按 `StackId` 查看返回的 `NotificationURLs`。响应字段不能当作写入参数。没有可靠回调时，按栈 ID 查询操作状态。

接口参考 [CreateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createstack)、[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)、[UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack)、[DeleteStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-deletestack)、[GetStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getstack)。
